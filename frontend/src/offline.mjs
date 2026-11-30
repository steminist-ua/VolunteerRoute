// The downloadable viewer runs this engine only against the labelled training graph.
const surfaceCost = {asphalt:.05,concrete:.12,paved:.25,paving_stones:.35,compacted:.45,gravel:.65,unpaved:.75,dirt:.9,ground:.9,sand:1,cobblestone:.55};
export const normalize = weights => {
  const sum=weights.reduce((a,b)=>a+b,0);
  if(weights.length!==4 || weights.some(x=>!Number.isFinite(x)||x<0||x>100) || !sum) throw Error("Укажіть ненульові ваги від 0 до 100.");
  return weights.map(w=>w/sum);
};
function distance([lat1,lon1],[lat2,lon2]) {
  const r=Math.PI/180;
  const h=Math.sin((lat2-lat1)*r/2)**2+Math.cos(lat1*r)*Math.cos(lat2*r)*Math.sin((lon2-lon1)*r/2)**2;
  return 12742000*Math.asin(Math.sqrt(Math.min(1,h)));
}
const round=(value,digits)=>Number(value.toFixed(digits));
function distinct(a,b) {
  const ids=shape=>shape.slice(1).map((p,i)=>[...shape[i],...p].map(v=>round(v,4)).join(","));
  const first=new Set(ids(a)), second=new Set(ids(b)), union=new Set([...first,...second]);
  return union.size>0 && [...union].filter(k=>!first.has(k)||!second.has(k)).length/union.size>=.22;
}
export function offlineCalculate({points,weights,profile},graph) {
  const normalized=normalize(weights), {nodes}=graph, keys=Object.keys(nodes);
  const byStart=new Map(keys.map(key=>[key,[]]));
  for(const [i,[a,b,speed,surface]] of graph.edges.entries()) {
    const shape=[nodes[a].slice(0,2),nodes[b].slice(0,2)];
    const meters=distance(...shape);
    byStart.get(a).push({i,a,b,meters,seconds:meters*3.6/speed,surface,signal:nodes[b][2],shape});
  }
  const edgeCost=(edge,w)=>edge.meters/1000*w[0]+edge.seconds/90*w[1]+edge.meters/1000*(surfaceCost[edge.surface]??.5)*w[2]+(edge.signal?w[3]:0);
  const snap=({lat,lon})=>{
    const nearest=keys.map(k=>[k,distance([lat,lon],nodes[k])]).sort((a,b)=>a[1]-b[1])[0];
    if(nearest[1]>1500)throw Error("Поблизу точки немає дороги в навчальному графі.");
    return nearest[0];
  };
  function path(a,b,weights,blocked) {
    const queue=[[0,a]], best=new Map([[a,0]]), prev=new Map();
    while(queue.length) {
      queue.sort((a,b)=>a[0]-b[0]||a[1].localeCompare(b[1],"en",{sensitivity:"variant",caseFirst:"upper"}));
      const [score,key]=queue.shift();
      if(score>best.get(key))continue;
      if(key===b) {
        const result=[];
        while(b!==a){const e=prev.get(b);result.unshift(e);b=e.a;}
        return result;
      }
      for(const edge of byStart.get(key)) {
        if(edge.i===blocked)continue;
        const next=score+edgeCost(edge,weights);
        if(next<(best.get(edge.b)??Infinity)){best.set(edge.b,next);prev.set(edge.b,edge);queue.push([next,edge.b]);}
      }
    }
    return undefined;
  }
  const ids=points.map(snap), pairs=ids.slice(1).map((end,i)=>[ids[i],end]);
  const base=pairs.map(([a,b])=>path(a,b,normalized));
  if(base.some(p=>!p)||!base.flat().length)throw Error("Оберіть різні точки з навчального графа.");
  const options=[base];
  for (let i=0;i<4;i++) {
    const w=[0,0,0,0];w[i]=1;
    options.push(pairs.map(([a,b])=>path(a,b,w)));
  }
  base.forEach((leg,i)=>leg.forEach(edge=>{
    const alternate=path(...pairs[i],normalized,edge.i);
    if(alternate)options.push(base.map((other,j)=>i===j?alternate:other));
  }));
  const sum=(rows,key)=>rows.reduce((s,e)=>s+e[key],0);
  function measure(legs) {
    const edges=legs.flat(), meters=sum(edges,"meters"), signals=edges.filter(e=>e.signal);
    const unique=new Set(signals.map(e=>e.b)).size;
    const coords=[...edges.map(e=>e.shape[0]),edges.at(-1).shape[1]];
    return {km:round(meters/1000,3),minutes:round(sum(edges,"seconds")/60,2),signal_count:unique,
      surface_coverage:round(sum(edges.filter(e=>e.surface in surfaceCost),"meters")/meters,3),
      signal_coverage:round(edges.filter(e=>e.signal!==null).length/edges.length,3),
      surface_penalty:round(edges.reduce((s,e)=>s+e.meters*(surfaceCost[e.surface]??.5),0)/meters,3),
      cost:round(edges.reduce((s,e)=>s+edgeCost(e,normalized),0)-(signals.length-unique)*normalized[3],5),
      shape:coords.map(([a,b])=>[b,a]),
      legs:legs.map(leg=>({km:round(sum(leg,"meters")/1000,3),minutes:round(sum(leg,"seconds")/60,2)}))};
  }
  const variants=[];
  for(const candidate of options.map(measure).sort((a,b)=>a.cost-b.cost||a.km-b.km)) {
    if(variants.every(v=>distinct(v.shape,candidate.shape)))variants.push(candidate);
    if(variants.length===4)break;
  }
  variants.forEach((v,i)=>Object.assign(v,{recommended:i===0,delta_km:round(v.km-variants[0].km,3),delta_minutes:round(v.minutes-variants[0].minutes,2)}));
  return {points,weights,profile,normalized,variants,demo:true,source:graph.name,
    method:"Шлях на зваженому графі",notice:"Навчальні дані. Геометрія умовна."};
}
