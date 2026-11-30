"""Reproducible synthetic graph for offline product demonstration only."""
import json
from pathlib import Path

nodes={
    "A":[48.4657,34.9858,True], "B":[48.4498,35.0457,True], "C":[48.4244,35.0769,None],
    "a1":[48.4588,35.0087,True],"a2":[48.4485,35.0254,True],"a3":[48.4494,35.0341,None],
    "b1":[48.4751,35.0062,None],"b2":[48.4699,35.0222,True],"b3":[48.4619,35.0418,None],
    "c1":[48.4405,35.0494,True],"c2":[48.4388,35.0630,None],"c3":[48.4298,35.0732,None],
    "d1":[48.4460,35.0674,None],"d2":[48.4418,35.0809,True],"d3":[48.4309,35.0880,None],
    "e1":[48.4438,35.0023,None],"e2":[48.4273,35.0256,True],"e3":[48.4296,35.0515,None],
    "K":[48.5125,34.6021,True],"k1":[48.5038,34.7296,None],"k2":[48.4875,34.8152,None],
    "k3":[48.4646,34.9125,True],"k4":[48.4511,34.7940,None],"k5":[48.4263,34.9062,None],
}
edges=[]
def way(ids,speed,surface):
    for a,b in zip(ids,ids[1:]):
        edges.extend(([a,b,speed,surface],[b,a,speed,surface]))
way(["A","a1","a2","a3","B"],35,"asphalt")
way(["A","b1","b2","b3","B"],61,"paving_stones")
way(["B","c1","c2","c3","C"],38,"asphalt")
way(["B","d1","d2","d3","C"],59,"paving_stones")
way(["A","e1","e2","e3","C"],28,None)
way(["K","k1","k2","k3","A"],80,"asphalt")
way(["k1","k4","k5","A"],55,"compacted")
path=Path(__file__).resolve().parents[1]/"fixtures"/"demo.json"
path.write_text(json.dumps({"name":"Навчальний граф Дніпра та Кам’янського","nodes":nodes,"edges":edges},ensure_ascii=False,indent=2)+"\n")
