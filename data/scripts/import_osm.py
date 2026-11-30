"""Convert a small OSM XML extract into a regional VolunteerRoute graph."""
import argparse
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

CAR={"motorway":100,"trunk":80,"primary":65,"secondary":55,"tertiary":45,
     "unclassified":35,"residential":30,"living_street":15,"service":15}
DENIED={"no","private","agricultural","forestry","delivery","destination","customers"}

def attrs(element):
    return {tag.attrib["k"]:tag.attrib["v"] for tag in element.findall("tag")}

def convert(path,name):
    root=ET.parse(path).getroot()
    nodes={}
    for n in root.findall("node"):
        tags=attrs(n)
        allowed=tags.get("motor_vehicle",tags.get("access")) not in DENIED and tags.get("barrier") not in ("block","bollard","gate")
        if allowed:
            nodes[n.attrib["id"]]=[float(n.attrib["lat"]),float(n.attrib["lon"]),
                 True if tags.get("highway")=="traffic_signals" else None]
    edges=[]
    for way in root.findall("way"):
        tags=attrs(way)
        if "access:conditional" in tags or "motor_vehicle:conditional" in tags or "oneway:conditional" in tags:
            continue
        kind=tags.get("highway","").removesuffix("_link")
        access=tags.get("motorcar",tags.get("motor_vehicle",tags.get("vehicle",tags.get("access"))))
        if kind not in CAR or access in DENIED:
            continue
        limit=re.fullmatch(r"([0-9]{1,3})(?:\s*(km/h|mph))?",tags.get("maxspeed",""))
        speed=max(5,min(130,round(int(limit[1]) * (1.60934 if limit[2]=="mph" else 1)))) if limit else CAR[kind]
        direction=tags.get("oneway","yes" if tags.get("junction")=="roundabout" or kind=="motorway" else "no")
        refs=[entry.attrib["ref"] for entry in way.findall("nd")]
        for a,b in zip(refs,refs[1:]):
            if a not in nodes or b not in nodes or a==b:
                continue
            if direction!="-1":
                edges.append([a,b,speed,tags.get("surface")])
            if direction not in {"yes","1","true"}:
                edges.append([b,a,speed,tags.get("surface")])
    used={node for a,b,*_ in edges for node in (a,b)}
    if not used:
        raise ValueError("Екстракт не містить придатних автомобільних доріг.")
    return {"name":name,"nodes":{key:nodes[key] for key in used},"edges":edges}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    parser.add_argument("destination",type=Path)
    parser.add_argument("--name",default="Регіональний граф OpenStreetMap")
    args=parser.parse_args()
    args.destination.write_text(json.dumps(convert(args.source,args.name),ensure_ascii=False))
