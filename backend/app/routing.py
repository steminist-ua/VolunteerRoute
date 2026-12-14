"""Car routing and multicriteria ranking, independent of the HTTP layer."""
from collections import defaultdict
from dataclasses import dataclass, replace
from functools import lru_cache
from heapq import heappop, heappush
import math
import logging
import json
import os
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from .signals import attach_signals

logger = logging.getLogger(__name__)

PROFILES = {
    "short": ("Найкоротший", [100, 0, 0, 0]),
    "fast": ("Найшвидший", [0, 100, 0, 0]),
    "comfort": ("Комфортний", [15, 20, 50, 15]),
    "balanced": ("Збалансований", [25, 25, 25, 25]),
    "volunteer": ("Волонтерська доставка", [25, 40, 25, 10]),
}
SURFACE = {"asphalt": 0.05, "concrete": 0.12, "paved": 0.25, "paving_stones": 0.35,
           "compacted": 0.45, "gravel": 0.65, "unpaved": 0.75, "dirt": 0.9, "ground": 0.9,
           "sand": 1.0, "cobblestone": 0.55}
NOTICE = ("Час руху розрахунковий. Дані OpenStreetMap можуть бути неповними. "
          "Перед виїздом перевірте актуальні обмеження та безпекову інформацію.")

class NoRoute(Exception):
    pass

class ProviderUnavailable(Exception):
    pass

def normalize(values):
    if len(values) != 4 or any(type(x) not in (int, float) or not math.isfinite(x) or not 0 <= x <= 100 for x in values):
        raise ValueError("Укажіть чотири ваги від 0 до 100.")
    total = sum(values)
    if not total:
        raise ValueError("Принаймні одна вага має бути більшою за нуль.")
    return tuple(x / total for x in values)

def distance(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 12742000 * math.asin(math.sqrt(min(1, h)))

@dataclass(frozen=True)
class Edge:
    key: str
    start: str
    end: str
    meters: float
    seconds: float
    surface: str | None
    signal: bool | None
    shape: tuple
    signal_ids: tuple = ()

def observed_signals(e):
    return e.signal_ids or ((e.end,) if e.signal else ())

def coefficients(e):
    return (e.meters / 1000, e.seconds / 90,
            e.meters / 1000 * SURFACE.get(e.surface, 0.50),
            float(len(observed_signals(e))))

def cost(e, weights):
    return sum(a*b for a,b in zip(coefficients(e), weights))

class Graph:
    def __init__(self, data):
        self.nodes = data["nodes"]
        self.name = data.get("name", "Дорожній граф")
        self.by_start = defaultdict(list)
        for i, entry in enumerate(data["edges"]):
            a, b, speed, surface = entry[:4]
            shape = tuple(map(tuple, entry[4])) if len(entry) > 4 else (tuple(self.nodes[a][:2]), tuple(self.nodes[b][:2]))
            meters = sum(distance(x,y) for x,y in zip(shape, shape[1:]))
            self.by_start[a].append(Edge(str(i), a, b, meters, meters * 3.6 / speed, surface, self.nodes[b][2], shape))

    def snap(self, point):
        coord = (point["lat"], point["lon"])
        nearest = min(self.nodes, key=lambda key: distance(coord, self.nodes[key][:2]))
        if distance(coord, self.nodes[nearest][:2]) > 1500:
            raise NoRoute("Поблизу точки немає доступної дороги в поточному графі.")
        return nearest

    def path(self, start, end, weights, blocked=frozenset()):
        queue = [(0.0, start)]
        best, parent = {start: 0.0}, {}
        while queue:
            score, node = heappop(queue)
            if score > best[node]:
                continue
            if node == end:
                path = []
                while node != start:
                    edge = parent[node]
                    path.append(edge)
                    node = edge.start
                return path[::-1]
            for edge in self.by_start[node]:
                if edge.key in blocked:
                    continue
                new = score + cost(edge, weights)
                if new < best.get(edge.end, math.inf):
                    best[edge.end], parent[edge.end] = new, edge
                    heappush(queue, (new, edge.end))
        raise NoRoute("Між сусідніми зупинками немає доступного автомобільного маршруту.")

    def candidates(self, points, weights):
        ids = list(map(self.snap, points))
        pairs = list(zip(ids, ids[1:]))
        base = [self.path(a,b,weights) for a,b in pairs]
        yield base
        for profile in ((1,0,0,0), (0,1,0,0), (0,0,1,0), (0,0,0,1)):
            yield [self.path(a,b,profile) for a,b in pairs]
        for index, ((a,b), leg) in enumerate(zip(pairs, base)):
            for edge in leg[::max(1, math.ceil(len(leg)/8))]:
                try:
                    alternative = self.path(a,b,weights,{edge.key})
                except NoRoute:
                    continue
                yield base[:index] + [alternative] + base[index+1:]

@lru_cache(maxsize=2)
def load_graph(path):
    with open(path, encoding="utf-8") as handle:
        return Graph(json.load(handle))

def fetch_json(url, payload=None, headers=None):
    request = Request(url, data=None if payload is None else json.dumps(payload).encode(),
                      headers={"User-Agent":os.environ.get("GEOCODER_AGENT","VolunteerRoute/0.1"),
                               "Accept":"application/json","Content-Type":"application/json", **(headers or {})})
    try:
        with urlopen(request, timeout=12) as response:
            return json.loads(response.read(16_000_000))
    except HTTPError as exc:
        logger.warning("Upstream %s returned HTTP %s", urlsplit(url).hostname, exc.code)
        if exc.code in (400, 404, 422) and payload is not None:
            raise NoRoute("Рушій не знайшов шлях між заданими точками.") from exc
        raise ProviderUnavailable("Зовнішній сервіс тимчасово не відповідає.") from exc
    except (URLError, OSError, ValueError) as exc:
        cause = exc.reason if isinstance(exc, URLError) else exc
        logger.warning("Upstream %s failed (%s)", urlsplit(url).hostname, type(cause).__name__)
        raise ProviderUnavailable("Зовнішній сервіс тимчасово не відповідає.") from exc

def polyline(encoded):
    values, current, shift = [], 0, 0
    for char in encoded:
        code = ord(char) - 63
        current |= (code & 31) << shift
        if code & 32:
            shift += 5
        else:
            values.append(~(current >> 1) if current & 1 else current >> 1)
            current = shift = 0
    if shift or len(values) % 2:
        raise ValueError("Некоректна геометрія маршруту.")
    lat = lon = 0
    shape = []
    for y,x in zip(values[::2],values[1::2]):
        lat += y
        lon += x
        shape.append((lat/1e6,lon/1e6))
    return tuple(shape)

def augment_signals(edges):
    matches=attach_signals(edges)
    return [replace(edge,signal=True,signal_ids=tuple(sorted(matches[edge.key])))
            if edge.key in matches else edge for edge in edges]

def valhalla_leg(base, leg):
    shape = polyline(leg["shape"])
    summary = leg["summary"]
    req = {"encoded_polyline":leg["shape"],"costing":"auto","shape_match":"edge_walk",
           "filters":{"action":"include","attributes":["edge.surface","edge.begin_shape_index",
                     "edge.end_shape_index","edge.end_node.elapsed_time","edge.end_node.traffic_signal"]}}
    try:
        attrs = fetch_json(base+"/trace_attributes",req).get("edges",[])
    except (NoRoute, ProviderUnavailable):
        attrs = []
    if not attrs or attrs[0].get("begin_shape_index") != 0 or attrs[-1].get("end_shape_index") != len(shape)-1:
        return augment_signals([Edge("trace", "", "", summary["length"]*1000, summary["time"], None, None, shape)])
    lengths, total = [], 0.0
    previous = 0
    for item in attrs:
        start, end = item.get("begin_shape_index"), item.get("end_shape_index")
        if start != previous or not isinstance(end,int) or not start < end < len(shape):
            return augment_signals([Edge("trace", "", "", summary["length"]*1000, summary["time"], None, None, shape)])
        part = shape[start:end+1]
        length = sum(distance(a,b) for a,b in zip(part,part[1:]))
        total += length
        lengths.append((part,length,item))
        previous = end
    elapsed = [item.get("end_node",{}).get("elapsed_time") for _,_,item in lengths]
    use_elapsed = all(isinstance(t,(int,float)) for t in elapsed) and elapsed[-1]>0 and elapsed==sorted(elapsed)
    last = 0
    edges = []
    aliases = {"smooth_paved":"asphalt","rough_paved":"paving_stones","compacted":"compacted"}
    for i,(part,length,item) in enumerate(lengths):
        fraction = length / total if total else 1 / len(lengths)
        signal = item.get("end_node",{}).get("traffic_signal")
        seconds = (elapsed[i]-last)/elapsed[-1]*summary["time"] if use_elapsed else summary["time"]*fraction
        if use_elapsed:
            last = elapsed[i]
        start, end = (f"{coord[0]:.6f},{coord[1]:.6f}" for coord in (part[0],part[-1]))
        surface = item.get("surface")
        edges.append(Edge(str(i),start,end,summary["length"]*1000*fraction,seconds,
                          aliases.get(surface,surface),True if signal is True else None,part))
    return augment_signals(edges)

@lru_cache(maxsize=96)
def valhalla_trip(base, a, b, mode):
    body = {"locations":[{"lat":x,"lon":y,"radius":700} for x,y in (a,b)],
            "costing":"auto","units":"kilometers","alternates":2,
            "costing_options":{"auto":{"shortest":True} if mode=="short" else {}}}
    res = fetch_json(base+"/route",body)
    trips = [res["trip"],*[alt["trip"] for alt in res.get("alternates",[])]]
    return [valhalla_leg(base,trip["legs"][0]) for trip in trips]

def valhalla_candidates(base, points, weights):
    all_legs = []
    for a,b in zip(points,points[1:]):
        coords = ((a["lat"],a["lon"]),(b["lat"],b["lon"]))
        options = list(valhalla_trip(base,*coords,"default"))
        try:
            options.extend(valhalla_trip(base,*coords,"short")[:1])
        except (NoRoute, ProviderUnavailable):
            pass
        all_legs.append(options)
    chosen = [min(options,key=lambda leg:sum(cost(e,weights) for e in leg)) for options in all_legs]
    yield chosen
    for i, options in enumerate(all_legs):
        for leg in options:
            yield chosen[:i] + [leg] + chosen[i+1:]

def summarize(legs, weights):
    edges = [e for leg in legs for e in leg]
    length = sum(e.meters for e in edges)
    observations = [node for edge in edges for node in observed_signals(edge)]
    signal_ids = set(observations)
    appearances = len(observations)
    known_surface = sum(e.meters for e in edges if e.surface in SURFACE)
    lines = []
    for leg in legs:
        for edge in leg:
            section = [[lon,lat] for lat,lon in edge.shape]
            if lines and lines[-1][-1] == section[0]:
                lines[-1].extend(section[1:])
            else:
                lines.append(section)
    return {"km":round(length/1000,3),"minutes":round(sum(e.seconds for e in edges)/60,2),
            "signal_count":len(signal_ids),"surface_coverage":round(known_surface/length,3) if length else 0,
            "signal_coverage":round(sum(e.signal is not None for e in edges)/len(edges),3) if edges else 0,
            "surface_penalty":round(sum(e.meters*SURFACE.get(e.surface,0.5) for e in edges)/length,3) if length else None,
            "cost":round(sum(cost(e,weights) for e in edges) - (appearances-len(signal_ids))*weights[3],5),
            "shape":[coord for line in lines for coord in line],"lines":lines,
            "legs":[{"km":round(sum(e.meters for e in leg)/1000,3),
                     "minutes":round(sum(e.seconds for e in leg)/60,2)} for leg in legs]}

def has_distinct_geometry(first, second):
    def links(shape):
        nodes = [tuple(round(value,4) for value in pt) for pt in shape]
        return set(zip(nodes,nodes[1:]))
    a,b = links(first),links(second)
    return bool(a|b) and len(a^b)/len(a|b)>=0.22

def calculate(points, raw, *, graph=None, demo=False):
    weights = normalize(raw)
    if graph is None and not demo:
        local = os.getenv("ROUTING_GRAPH")
        graph = load_graph(local) if local else None
    if graph:
        source = graph.name
        choices = graph.candidates(points,weights)
    elif os.getenv("VALHALLA_URL"):
        base = os.environ["VALHALLA_URL"].rstrip("/")
        source = "Valhalla / OpenStreetMap"
        choices = valhalla_candidates(base,points,weights)
    elif os.getenv("HEIGIT_API_KEY"):
        from .heigit import candidates
        source = "openrouteservice (HeiGIT) / OpenStreetMap"
        choices = candidates(points,weights)
    else:
        raise ProviderUnavailable("Сервер маршрутизації ще не налаштовано. Можна відкрити демонстрацію.")
    variants = sorted((summarize(legs,weights) for legs in choices),key=lambda x:(x["cost"],x["km"]))
    if not variants or not variants[0]["shape"]:
        raise NoRoute("Оберіть різні точки на дорожній мережі.")
    selected = []
    for variant in variants:
        if all(has_distinct_geometry(variant["shape"], current["shape"]) for current in selected):
            selected.append(variant)
        if len(selected)==4:
            break
    for index,variant in enumerate(selected):
        variant["delta_km"] = round(variant["km"]-selected[0]["km"],3)
        variant["delta_minutes"] = round(variant["minutes"]-selected[0]["minutes"],2)
        variant["recommended"] = index == 0
    return {"points":points,"weights":list(raw),"normalized":weights,"variants":selected,"source":source,
            "demo":demo,"notice":NOTICE,"method":"Шлях на зваженому графі" if graph else "Ранжування варіантів дорожнього рушія"}
