"""Build the optional read-only signal lookup from a filtered OSM XML extract."""
import argparse
from pathlib import Path
import math
import sqlite3
import xml.etree.ElementTree as ET

def build(source,target):
    if target.exists():
        raise FileExistsError("Оберіть новий шлях для індексу.")
    tmp=target.with_suffix(".working")
    if tmp.exists():
        raise FileExistsError("Вже існує тимчасовий файл індексу.")
    database=sqlite3.connect(tmp)
    try:
        database.execute("CREATE TABLE signals(id INTEGER PRIMARY KEY,lat REAL,lon REAL,lat_cell INTEGER,lon_cell INTEGER)")
        with database:
            root=None
            for action,element in ET.iterparse(source,events=("start","end")):
                if root is None:
                    root=element
                if action=="end" and element.tag in ("node","way","relation"):
                    if element.tag=="node" and any(a.get("k")=="highway" and a.get("v")=="traffic_signals" for a in element):
                        lat,lon=float(element.get("lat")),float(element.get("lon"))
                        database.execute("INSERT INTO signals VALUES(?,?,?,?,?)",(int(element.get("id")),lat,lon,
                                         math.floor(lat/.01),math.floor(lon/.01)))
                    root.remove(element)
            database.execute("CREATE INDEX by_cell ON signals(lat_cell,lon_cell)")
    except BaseException:
        database.close()
        tmp.unlink(missing_ok=True)
        raise
    database.close()
    tmp.rename(target)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("osm_xml",type=Path)
    parser.add_argument("index_file",type=Path)
    args=parser.parse_args()
    build(args.osm_xml,args.index_file)
