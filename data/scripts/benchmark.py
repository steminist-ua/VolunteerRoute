"""Measure repeatable experiments on the labelled synthetic test network."""
import csv
from pathlib import Path
from statistics import median
from time import perf_counter

from app.routing import PROFILES, calculate, load_graph

ROOT=Path(__file__).resolve().parents[2]
g=load_graph(str(ROOT/"data"/"fixtures"/"demo.json"))
scenarios={"Дніпро":["A","B","C"],"Кам’янське → Дніпро":["K","A","B"]}
data=[]
for label,nodes in scenarios.items():
    points=[{"name":k,"lat":g.nodes[k][0],"lon":g.nodes[k][1]} for k in nodes]
    for profile,(name,weights) in PROFILES.items():
        output=calculate(points,weights,graph=g,demo=True)
        times=[]
        for _ in range(30):
            start=perf_counter()
            calculate(points,weights,graph=g,demo=True)
            times.append((perf_counter()-start)*1000)
        v=output["variants"][0]
        data.append([label,name," / ".join(map(str,weights)),v["km"],v["minutes"],v["surface_coverage"],
                     v["signal_count"],v["signal_coverage"],v["cost"],len(output["variants"])-1,
                     round(median(times),3),len(v["legs"])])
headers=["Сценарій","Профіль","Ваги","км","хв","Покриття","Відомі світлофори","Частка ребер зі спостереженнями",
         "Оцінка","Альтернативи","Медіана, мс","Відрізки"]
with (ROOT/"docs"/"research"/"experiments.csv").open("w",encoding="utf-8-sig",newline="") as file:
    writer=csv.writer(file,lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(data)
print(f"{len(data)} сценаріїв, медіани {min(d[10] for d in data):.3f}–{max(d[10] for d in data):.3f} мс")
