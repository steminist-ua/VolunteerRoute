import { useEffect, useRef, useState } from "react";
import type { PointerEvent } from "react";
import { Icon } from "./icons";
import { colors, validPoint, type Point, type Variant } from "./model";

const TILE=256, DEFAULT: [number,number]=[48.451,35.035];
function project(lat: number, lon:number, zoom:number) {
  const size=TILE*2**zoom;
  const y=Math.log(Math.tan(Math.PI/4 + Math.max(-85,Math.min(85,lat))*Math.PI/360));
  return [(lon+180)/360*size,(1-y/Math.PI)/2*size];
}
function unproject(x:number,y:number,zoom:number): [number,number] {
  const size=TILE*2**zoom;
  return [180/Math.PI*Math.atan(Math.sinh(Math.PI*(1-2*y/size))),x/size*360-180];
}
const minmax=(v:number,a:number,b:number)=>Math.max(a,Math.min(b,v));

export function RouteMap({points,variants=[],selected=0,demo=false,placing=false,onPoint,onMove,interactive=true}:
 {points: Point[]; variants?: Variant[]; selected?:number; demo?:boolean; placing?:boolean;
   onPoint?:(lat:number,lon:number)=>void;onMove?:(i:number,lat:number,lon:number)=>void;interactive?:boolean}) {
  const el=useRef<HTMLDivElement>(null);
  const [size,setSize]=useState([850,500]);
  const [view,setView]=useState({center:DEFAULT,zoom:13});
  const drag=useRef<{x:number;y:number; origin:number[]; marker?:number; moved:boolean}|null>(null);
  const [tileFailed,setTileFailed]=useState(false);
  const [tileLoaded,setTileLoaded]=useState(false);
  const [ghost,setGhost]=useState<{index:number;lat:number;lon:number}|null>(null);
  useEffect(()=>{
    if(!el.current) return;
    const observer=new ResizeObserver(entries=>{
      const box=entries[0].contentRect; if(box.width>0) setSize([box.width,box.height]);
    });
    observer.observe(el.current);return ()=>observer.disconnect();
  },[]);
  function fit() {
    const coords=variants.length ? variants.flatMap(v=>v.shape.map(([lon,lat])=>[lat,lon])) : points.filter(validPoint).map(p=>[p.lat,p.lon]);
    if (!coords.length) {setView({center:[49,31],zoom:6});return;}
    const lat=coords.map(c=>c[0]), lon=coords.map(c=>c[1]);
    const a=lat.reduce((a,b)=>Math.min(a,b)),b=lat.reduce((a,b)=>Math.max(a,b)),c=lon.reduce((a,b)=>Math.min(a,b)),d=lon.reduce((a,b)=>Math.max(a,b));
    const [x,y]=project(a,c,0),[xx,yy]=project(b,d,0);
    const z=Math.floor(Math.log2(Math.min((size[0]-100)/Math.max(.0001,xx-x),(size[1]-120)/Math.max(.0001,y-yy))));
    setView({center:unproject((x+xx)/2,(y+yy)/2,0), zoom:minmax(z,5,15)});
  }
  useEffect(()=>{fit();},[variants.length ? variants[0].shape : points.length, size[0]<600]);
  const [w,h]=size, {zoom,center}=view;
  const [cx,cy]=project(center[0],center[1],zoom);
  const left=cx-w/2, top=cy-h/2;
  const pos=(lat:number,lon:number)=>{const [x,y]=project(lat,lon,zoom);return [x-left,y-top];};
  const tiles=[];
  for(let x=Math.floor(left/TILE);x<=Math.floor((left+w)/TILE);x++) {
    for(let y=Math.floor(top/TILE);y<=Math.floor((top+h)/TILE);y++) {
      if (x<0||x>=2**zoom||y<0||y>=2**zoom) continue;
      const template=import.meta.env.VITE_TILE_URL || "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
      tiles.push(<img key={`${zoom}/${x}/${y}`} draggable={false} alt="" className="tile" src={template.replace("{z}",String(zoom)).replace("{x}",String(x)).replace("{y}",String(y))}
        onLoad={()=>setTileLoaded(true)} onError={e=>{e.currentTarget.style.opacity="0";setTileFailed(true);}} style={{left:x*TILE-left,top:y*TILE-top}}/>);
    }
  }
  function begin(e:PointerEvent<HTMLDivElement>) {
    if(!interactive||e.button!==0||(e.target as HTMLElement).closest("button,a"))return;
    e.currentTarget.setPointerCapture(e.pointerId);
    const marker=(e.target as HTMLElement).closest("[data-marker]")?.getAttribute("data-marker");
    drag.current={x:e.clientX,y:e.clientY,origin:[cx,cy],marker:marker===undefined?undefined:Number(marker),moved:false};
  }
  function pointer(e:PointerEvent<HTMLDivElement>) {
    const box=e.currentTarget.getBoundingClientRect();
    return unproject(left+e.clientX-box.left,top+e.clientY-box.top,zoom);
  }
  function move(e:PointerEvent<HTMLDivElement>) {
    if(!drag.current)return;
    const dx=e.clientX-drag.current.x,dy=e.clientY-drag.current.y;
    if(Math.hypot(dx,dy)<3&&!drag.current.moved)return;
    drag.current.moved=true;
    if(drag.current.marker!==undefined) {
      const [lat,lon]=pointer(e);setGhost({index:drag.current.marker,lat,lon});
    } else if(!placing) {
      setView({zoom,center:unproject(drag.current.origin[0]-dx,drag.current.origin[1]-dy,zoom)});
    }
  }
  function end(e:PointerEvent<HTMLDivElement>) {
    if(!drag.current)return;
    const [lat,lon]=pointer(e);
    if(drag.current.marker!==undefined&&drag.current.moved)onMove?.(drag.current.marker,lat,lon);
    else if(placing&&!drag.current.moved)onPoint?.(lat,lon);
    drag.current=null;setGhost(null);
  }
  const geometry=(line: [number,number][])=>line.map(([lon,lat])=>pos(lat,lon).join(",")).join(" ");
  const lines=[...variants.keys()].filter(i=>i!==selected).reverse().concat(variants[selected]?[selected]:[]);
  const river: [number,number][]= [[34.96,48.503],[34.99,48.491],[35.015,48.485],[35.036,48.476],[35.061,48.469],[35.074,48.46],[35.082,48.447],[35.093,48.431],[35.106,48.418],[35.127,48.403]];
  return <div className={"map "+(placing?"placing":"")} ref={el} aria-label={demo?"Навчальна схема маршрутів":"Карта автомобільних маршрутів"}
      onPointerDown={begin} onPointerMove={move} onPointerUp={end} onPointerCancel={()=>{drag.current=null;setGhost(null);}}>
    {demo ? <div className="schematic" aria-hidden="true"/> : tiles}
    {!demo&&tileFailed&&!tileLoaded&&<div className="map-source-error">Картографічний фон недоступний</div>}
    <svg className="map-vectors" width={w} height={h} viewBox={`0 0 ${w} ${h}`} aria-hidden="true">
      {demo&&<><polyline points={geometry(river)} className="river" strokeWidth={minmax(2**(zoom-10)*9,8,60)}/>
        {[[48.479,35.011,"Амур"],[48.471,35.069,"Сонячний"],[48.456,35.028,"ДНІПРО"],[48.434,35.057,"Нагірний"],[48.436,35.011,"Робоча"],[48.514,34.602,"КАМ’ЯНСЬКЕ"]].map(([lat,lon,label])=>{
          const [x,y]=pos(Number(lat),Number(lon));return <text className={String(label)===String(label).toUpperCase()?"city-label":"area-label"} key={label} x={x} y={y}>{label}</text>;
        })}</>}
      {lines.map(i=><g key={i}>{(variants[i].lines||[variants[i].shape]).map((line,k)=><g key={k}><polyline className="route-halo" points={geometry(line)} strokeWidth={i===selected?9:6}/>
        <polyline points={geometry(line)} fill="none" stroke={colors[i]} strokeWidth={i===selected?5.5:3.5} strokeDasharray={i===selected?undefined:"7 6"} opacity={i===selected?1:.73} strokeLinecap="round" strokeLinejoin="round"/></g>)}</g>)}
    </svg>
    {points.map((p,i)=>{
      const point=ghost?.index===i?{...p,lat:ghost.lat,lon:ghost.lon}:p;
      if(!validPoint(point)) return null;
      const [x,y]=pos(point.lat,point.lon);
      return <span key={i} className={`pin pin-${i===0?"start":i===points.length-1?"end":"middle"}`}
        data-marker={i} style={{left:x,top:y}} title={p.name}>{i===0?"А":i===points.length-1?"Б":i}</span>;
    })}
    {interactive&&<><div className="map-top"><span className="map-chip"><Icon name="map" size={15}/>{demo?"Навчальна схема":"Карта України"}</span></div>
      <div className="zoom-controls"><button aria-label="Збільшити масштаб" onClick={()=>setView({...view,zoom:minmax(zoom+1,5,17)})}><Icon name="plus" size={17}/></button><button aria-label="Зменшити масштаб" onClick={()=>setView({...view,zoom:minmax(zoom-1,5,17)})}><Icon name="minus" size={17}/></button><button aria-label="Показати весь маршрут" onClick={fit}><Icon name="target" size={17}/></button></div>
      {placing&&<div className="placing-tip">Натисніть на карту, щоб поставити точку</div>}
      {variants.length>0&&<div className="map-legend"><span><i style={{background:colors[selected]}}/> Обраний маршрут</span>{variants.length>1&&<span><i className="dash"/> Альтернативи</span>}</div>}
    </>}
    {!demo&&<a className="attribution" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap</a>}
  </div>;
}
