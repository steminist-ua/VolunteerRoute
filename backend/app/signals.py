"""Optional positive-only signal observations from a dated OpenStreetMap extract."""
from collections import defaultdict
from contextlib import closing
import math
import os
from pathlib import Path
import sqlite3

GRID=.01
RADIUS=13

def cells(lat,lon):
    return math.floor(lat/GRID),math.floor(lon/GRID)

def offset(start,point,scale):
    return (point[1]-start[1])*scale,(point[0]-start[0])*111_195

def near_segment(point,a,b):
    scale=111_195*math.cos(math.radians((a[0]+b[0])/2))
    x,y=offset(a,point,scale)
    dx,dy=offset(a,b,scale)
    length=dx*dx+dy*dy
    factor=min(1,max(0,(x*dx+y*dy)/length)) if length else 0
    return math.hypot(x-factor*dx,y-factor*dy)

def attach_signals(edges):
    """Return edge-key to OSM-node matches. A nearby signal suggests an observation, not a verified movement."""
    path=os.getenv("SIGNAL_INDEX")
    if not path:
        return {}
    filename=Path(path)
    if not filename.is_file():
        return {}
    by_cell=defaultdict(list)
    buffer=.00021
    for edge in edges:
        for a,b in zip(edge.shape,edge.shape[1:]):
            low=cells(min(a[0],b[0])-buffer,min(a[1],b[1])-buffer)
            high=cells(max(a[0],b[0])+buffer,max(a[1],b[1])+buffer)
            if (high[0]-low[0]+1)*(high[1]-low[1]+1)>100:
                continue
            for i in range(low[0],high[0]+1):
                for j in range(low[1],high[1]+1):
                    by_cell[(i,j)].append((edge.key,a,b))
    matches=defaultdict(set)
    with closing(sqlite3.connect(filename.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        for (i,j),segments in by_cell.items():
            rows=db.execute("SELECT id,lat,lon FROM signals WHERE lat_cell=? AND lon_cell=?",(i,j))
            for node,lat,lon in rows:
                for key,a,b in segments:
                    if near_segment((lat,lon),a,b)<=RADIUS:
                        matches[key].add("osm:"+str(node))
    return matches
