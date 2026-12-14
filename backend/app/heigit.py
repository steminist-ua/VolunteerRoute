"""Hosted openrouteservice and Pelias adapters."""
from functools import lru_cache
import os
from urllib.parse import urlencode

DIRECTIONS = "https://api.heigit.org/openrouteservice/v2/directions/driving-car/geojson"
PELIAS = "https://api.heigit.org/pelias/v1"
SURFACES = {1:"paved",2:"unpaved",3:"asphalt",4:"concrete",5:"cobblestone",
            8:"compacted",9:"gravel",10:"gravel",11:"dirt",12:"ground",14:"paving_stones",15:"sand"}


def edges_from_feature(feature):
    from .routing import Edge, NoRoute, augment_signals, distance

    shape=tuple((lat,lon) for lon,lat,*_ in feature["geometry"]["coordinates"])
    if len(shape)<2:
        raise NoRoute("Між заданими точками не знайдено автомобільного відрізка.")
    props=feature["properties"]
    summary=props["summary"]
    surfaces=[None]*(len(shape)-1)
    for start,end,kind in props.get("extras",{}).get("surface",{}).get("values",[]):
        if 0<=start<end<len(shape):
            surfaces[start:end]=[SURFACES.get(kind)]*(end-start)
    lengths=[distance(a,b) for a,b in zip(shape,shape[1:])]
    total=sum(lengths)
    if not total:
        raise NoRoute("Точки прив’язані до однієї ділянки дороги.")
    edges=[]
    start=0
    while start<len(lengths):
        end=start+1
        while end<len(lengths) and surfaces[end]==surfaces[start]:
            end+=1
        portion=sum(lengths[start:end])/total
        edges.append(Edge(str(start),str(shape[start]),str(shape[end]),summary["distance"]*portion,
                          summary["duration"]*portion,surfaces[start],None,shape[start:end+1]))
        start=end
    return augment_signals(edges)


@lru_cache(maxsize=64)
def request_leg(start,stop,preference,alternatives):
    from .routing import fetch_json, NoRoute
    body={"coordinates":[list(start),list(stop)],"preference":preference,"instructions":False,
          "extra_info":["surface"],"radiuses":[700,700]}
    if alternatives:
        body["alternative_routes"]={"target_count":3,"share_factor":0.75,"weight_factor":1.5}
    try:
        response=fetch_json(DIRECTIONS,body,{
            "Authorization":os.environ["HEIGIT_API_KEY"],
            "Accept":"application/geo+json, application/json;q=0.9",
        })
    except NoRoute:
        if alternatives:
            return request_leg(start,stop,preference,False)
        raise
    features=response.get("features",[])
    if not features:
        raise NoRoute("Рушій не знайшов автомобільного шляху.")
    return [edges_from_feature(f) for f in features]


def candidates(points,weights):
    from .routing import cost, distance, NoRoute, ProviderUnavailable
    legs=[]
    for start,stop in zip(points,points[1:]):
        a,b=(start["lon"],start["lat"]),(stop["lon"],stop["lat"])
        options=list(request_leg(a,b,"fastest",distance(a[::-1],b[::-1])<85_000))
        try:
            options.extend(request_leg(a,b,"shortest",False))
        except (NoRoute, ProviderUnavailable):
            pass
        legs.append(options)
    best=[min(options,key=lambda leg:sum(cost(e,weights) for e in leg)) for options in legs]
    yield best
    for i,options in enumerate(legs):
        for option in options:
            yield best[:i]+[option]+best[i+1:]


@lru_cache(maxsize=128)
def lookup(action,querystring):
    from .routing import fetch_json
    result=fetch_json(f"{PELIAS}/{action}?{querystring}",headers={"Authorization":os.environ["HEIGIT_API_KEY"]})
    rows=[]
    for item in result.get("features",[]):
        lon,lat,*_=item["geometry"]["coordinates"]
        props=item["properties"]
        if 44<=lat<=53 and 22<=lon<=41 and props.get("country_a")=="UKR":
            rows.append({"name":props.get("name") or props["label"],"address":props["label"],"lat":lat,"lon":lon})
    return rows


def geocode(action,args):
    query={"size":6,"boundary.country":"UKR","lang":"uk"}
    if action=="search":
        query["text"]=args["q"]
    else:
        query.update({"point.lat":args["lat"],"point.lon":args["lon"],"size":1})
    return lookup(action,urlencode(query))
