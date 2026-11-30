import { useEffect, useRef, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { Icon } from "./icons";
import { RouteMap } from "./map";
import { api, blankPoint, cityNames, colors, download, draftKey, err, format, json, minutes, profiles, scenarios, validPoint } from "./model";
import type { Draft, Item, Point, Result, User } from "./model";

const criteria=[["road","Відстань"],["clock","Час руху"],["layers","Покриття"],["signal","Світлофори"]];
const marker=(i:number,length:number)=>i===0?"А":i===length-1?"Б":String(i);

export function Notice({message}: {message: string}) {
  return message?<div className="notice" role="status"><Icon name="info" size={17}/><span>{message}</span></div>:null;
}
export function Modal({title,onClose,children}: {title:string;onClose:()=>void;children:ReactNode}) {
  const dialog=useRef<HTMLDialogElement>(null);
  useEffect(()=>{dialog.current?.showModal();},[]);
  return <dialog ref={dialog} onCancel={onClose} onClick={e=>{if(e.target===e.currentTarget)onClose();}}>
    <div className="dialog-head"><h2>{title}</h2><button className="icon-btn" aria-label="Закрити" onClick={onClose}><Icon name="x"/></button></div>
    {children}
  </dialog>;
}
function PointEditor({point,onChange,onMap,close,demo}: {point:Point;onChange:(p:Point)=>void;onMap:()=>void;close:()=>void;demo:boolean}) {
  const [draft,setDraft]=useState(point),[query,setQuery]=useState(point.address||point.name);
  const [choices,setChoices]=useState<Point[]>([]),[message,setMessage]=useState(""),[busy,setBusy]=useState(false);
  async function search() {
    if(!query.trim())return;
    setMessage("");setBusy(true);
    try {
      const offline=cityNames.filter(p=>p.name.toLowerCase().includes(query.trim().toLowerCase())).map(p=>({...p,address:p.name+", Україна"}));
      if(demo){setChoices(scenarios.city.concat(scenarios.region).filter(p=>(p.name+p.address).toLowerCase().includes(query.toLowerCase())));return;}
      try {setChoices(await api<Point[]>("/geocode/search?q="+encodeURIComponent(query)));}
      catch(e){setChoices(offline);setMessage(err(e)+(offline.length?" Показано доступні міста.":""));}
    } finally {setBusy(false);}
  }
  function save(e:FormEvent) {
    e.preventDefault();
    if(!validPoint(draft)){setMessage("Заповніть назву та координати або виберіть точку на карті.");return;}
    onChange(draft);
  }
  return <Modal title="Дані зупинки" onClose={close}>
    <form className="stack" onSubmit={save}>
      <label>Місце або адреса<div className="inline"><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Наприклад, Дніпро" onKeyDown={e=>{if(e.key==="Enter"){e.preventDefault();void search();}}}/><button type="button" className="secondary" onClick={search} disabled={busy}>{busy?"Пошук…":"Знайти"}</button></div></label>
      {choices.length>0&&<div className="search-results">{choices.map((p,i)=><button type="button" key={i} onClick={()=>{setDraft({...p,note:draft.note});setQuery(p.address);setChoices([]);}}>{p.name}<small>{p.address}</small></button>)}</div>}
      <label>Назва<input value={draft.name} maxLength={100} onChange={e=>setDraft({...draft,name:e.target.value})}/></label>
      <label>Адреса<input value={draft.address} maxLength={350} onChange={e=>setDraft({...draft,address:e.target.value})}/></label>
      <div className="inline"><label>Широта<input type="number" step="any" min="44" max="53" value={Number.isFinite(draft.lat)?draft.lat:""} onChange={e=>setDraft({...draft,lat:e.target.valueAsNumber})}/></label>
        <label>Довгота<input type="number" step="any" min="22" max="41" value={Number.isFinite(draft.lon)?draft.lon:""} onChange={e=>setDraft({...draft,lon:e.target.valueAsNumber})}/></label></div>
      <label>Примітка<textarea maxLength={500} value={draft.note||""} onChange={e=>setDraft({...draft,note:e.target.value})}/></label>
      <Notice message={message}/>
      <div className="dialog-actions"><button type="button" className="secondary" onClick={onMap}><Icon name="pin" size={17}/> На карті</button><button className="primary">Застосувати</button></div>
    </form>
  </Modal>;
}

export function Planner({demo,user}: {demo:boolean;user?:User}) {
  const initial=useRef<{ draft:Draft; result?:Result } | null>(null);
  if(!initial.current) {
    const raw=!demo?sessionStorage.getItem(draftKey):null;
    const profile=user?.profile||"volunteer";
    initial.current=raw?JSON.parse(raw):{draft:{points:demo?scenarios.city:[blankPoint(),blankPoint()],weights:profiles[profile].weights,profile}};
  }
  const [draft,setDraft]=useState<Draft>(initial.current!.draft);
  const [result,setResult]=useState<Result|undefined>(initial.current!.result);
  const [selected,setSelected]=useState(initial.current!.result?.selected||0);
  const [busy,setBusy]=useState(false),[message,setMessage]=useState(""),[scenario,setScenario]=useState("city");
  const [tab,setTab]=useState("route"),[mobile,setMobile]=useState("all");
  const [editing,setEditing]=useState<number|null>(null),[placing,setPlacing]=useState<number|null>(null);
  const [saveType,setSaveType]=useState<"route"|"template"|null>(null),[label,setLabel]=useState("");
  const [exporting,setExporting]=useState(false);
  const dragged=useRef<number|null>(null),request=useRef<AbortController|null>(null);
  const {points,weights,profile}=draft;
  const sum=weights.reduce((a,b)=>a+b,0), variant=result?.variants[selected];
  useEffect(()=>{
    if(!demo)sessionStorage.removeItem(draftKey);
    else void calculate(draft,"map");
    return ()=>request.current?.abort();
  },[]);
  function change(next:Draft) {
    request.current?.abort();setBusy(false);setMessage("");setResult(undefined);setSelected(0);setDraft(next);
  }
  async function calculate(input=draft,show="results") {
    request.current?.abort();
    const controller=new AbortController(); request.current=controller;
    setBusy(true);setMessage("");
    try {
      const response=await api<Result>(demo?"/demo/calculate":"/routes/calculate",{...json("POST",input),signal:controller.signal});
      if(controller.signal.aborted)return;
      setResult(response);setSelected(0);setMobile(show);
    } catch(e){if(!controller.signal.aborted)setMessage(err(e));}
    finally{if(!controller.signal.aborted)setBusy(false);}
  }
  function updatePoint(index:number,point:Point) {
    setEditing(null);setPlacing(null);change({...draft,points:points.map((p,i)=>i===index?point:p)});
  }
  function coords(index:number,lat:number,lon:number) {
    const prev=points[index];
    updatePoint(index,{...prev,name:prev.name||"Точка на карті",address:`${lat.toFixed(5)}, ${lon.toFixed(5)}`,lat,lon});
    if(!demo)void api<Point[]>(`/geocode/reverse?lat=${lat}&lon=${lon}`).then(([resolved])=>{
      if(resolved)setDraft(current=>({...current,points:current.points.map((p,i)=>i===index&&p.lat===lat&&p.lon===lon?{...resolved,lat,lon,note:p.note}:p)}));
    }).catch(()=>{});
  }
  function shift(from:number,to:number) {
    if(from===to||to<=0||to>=points.length-1)return;
    const next=points.slice();next.splice(to,0,next.splice(from,1)[0]);change({...draft,points:next});
  }
  function chooseProfile(key:string) {
    change({...draft,profile:key,weights:profiles[key].weights});
  }
  function startSave(kind:"route"|"template") {
    setLabel(points[0].name+" → "+points.at(-1)?.name);setSaveType(kind);
  }
  async function save(e:FormEvent) {
    e.preventDefault();
    try {
      await api<Item>(saveType==="route"?"/routes":"/templates",json("POST",saveType==="route"?
        {title:label,calculation_id:result?.calculation_id,selected}:{...draft,title:label}));
      setSaveType(null);setMessage("Збережено у вашому кабінеті.");
    } catch(e){setMessage(err(e));}
  }
  async function exportFile(kind:string) {
    if(!result)return;
    if(kind==="print"){window.print();return;}
    try {
      const itemPath=result.saved_id?"/routes/"+result.saved_id:result.calculation_id?"/history/"+result.calculation_id:null;
      if(itemPath) {
        const out=await api<unknown>(`${itemPath}/export?format=${kind}&selected=${selected}`);
        download("volunteer-route."+kind,out);
      } else if(kind==="json")download("volunteer-route.json",{...result,selected});
      setExporting(false);
    } catch(e){setMessage(err(e));}
  }
  return <section className={`planner mobile-${mobile}`}>
    <div className="page-head"><div><div className="breadcrumb">Робочий простір <Icon name="chevron" size={13}/> Планувальник</div>
      <h1>Планувальник маршрутів</h1><p>Побудуйте маршрут доставки з урахуванням ваших пріоритетів.</p></div>
      {demo?<label className="scenario-control"><Icon name="layers" size={17}/><select aria-label="Навчальний сценарій" value={scenario} onChange={e=>{
        const key=e.target.value;setScenario(key);
        const next={...draft,points:scenarios[key]};change(next);void calculate(next,"map");
      }}><option value="city">Міський сценарій</option><option value="region">Міжміський сценарій</option></select></label>:
        <button className="secondary" onClick={()=>{change({points:[blankPoint(),blankPoint()],weights:profiles[user?.profile||"volunteer"].weights,profile:user?.profile||"volunteer"});setMobile("all");}}><Icon name="plus" size={17}/> Новий маршрут</button>}
    </div>
    <div className="mobile-switch" aria-label="Область планувальника">
      {[["all","Налаштування"],["map","Карта"],["results","Результати"]].map(([key,value])=><button className={mobile===key?"active":""} key={key} onClick={()=>setMobile(key)}>{value}</button>)}
    </div>
    <div className="planner-grid">
      <section className="card config">
        <div className="config-head"><span className="square-icon"><Icon name="route" size={21}/></span><div><h2>Параметри маршруту</h2><small>{demo?"Демонстраційний режим":"Автомобільна доставка"}</small></div></div>
        <div className="tabs"><button className={tab==="route"?"active":""} onClick={()=>setTab("route")}><Icon name="pin" size={16}/> Зупинки</button>
        <button className={tab==="weights"?"active":""} onClick={()=>setTab("weights")}><Icon name="sliders" size={16}/> Критерії</button></div>
        {tab==="route"?<>
          <div className="section-label"><h3>Точки доставки</h3><span>{points.length} із 12</span></div>
          <div className="stop-list">{points.map((p,i)=><div key={i} className="stop-row"
            onDragOver={e=>{if(i>0&&i<points.length-1)e.preventDefault();}}
            onDrop={()=>{if(dragged.current!==null)shift(dragged.current,i);dragged.current=null;}}>
            <div className={`stop-id ${i===0?"start":i===points.length-1?"end":""}`}>{marker(i,points.length)}</div>
            <button className="stop-card" onClick={()=>setEditing(i)}><small>{i===0?"Початок":i===points.length-1?"Фініш":`Зупинка ${i}`}</small><strong>{p.name||"Укажіть адресу"}</strong>{p.address&&<span>{p.address}</span>}</button>
            {i>0&&i<points.length-1&&<div className="stop-actions"><button draggable="true" className="icon-btn grip" aria-label={`Перемістити зупинку ${i}`} title="Перетягніть або натисніть стрілки вгору чи вниз"
              onDragStart={e=>{dragged.current=i;e.dataTransfer.setData("text/plain",String(i));}} onDragEnd={()=>{dragged.current=null;}}
              onKeyDown={e=>{if(e.key==="ArrowUp"||e.key==="ArrowDown"){e.preventDefault();shift(i,i+(e.key==="ArrowUp"?-1:1));}}}><Icon name="grip" size={16}/></button>
              <button className="icon-btn" aria-label={`Видалити зупинку ${i}`} onClick={()=>change({...draft,points:points.filter((_,k)=>k!==i)})}><Icon name="x" size={14}/></button></div>}
          </div>)}</div>
          <button className="add-stop" disabled={points.length>=12} onClick={()=>{change({...draft,points:[...points.slice(0,-1),blankPoint(),points.at(-1)!]});setEditing(points.length-1);}}><Icon name="plus" size={16}/> Додати зупинку</button>
          <div className="profile-box"><Icon name="sliders" size={21}/><button onClick={()=>setTab("weights")}><small>Профіль оптимізації</small><strong>{profiles[profile].name}</strong></button><button aria-label="Налаштувати критерії" className="icon-btn" onClick={()=>setTab("weights")}><Icon name="chevron" size={17}/></button></div>
        </>:<div className="weight-panel"><label>Профіль оптимізації<select value={profile} onChange={e=>chooseProfile(e.target.value)}>{Object.entries(profiles).map(([key,p])=><option key={key} value={key}>{p.name}</option>)}</select></label>
          {criteria.map(([icon,criterion],i)=><label className="slider" key={criterion}><span><Icon name={icon} size={17}/>{criterion}<strong>{sum?format(weights[i]/sum*100,1):0}%</strong></span>
            <input type="range" min={0} max={100} value={weights[i]} aria-label={criterion} onChange={e=>change({...draft,profile:"custom",weights:weights.map((w,j)=>i===j?Number(e.target.value):w)})}/></label>)}
          <p className="muted">Відсотки показують внесок кожного критерію в оцінку.</p></div>}
        <button className="primary calculate" disabled={busy||!sum||!points.every(validPoint)} onClick={()=>void calculate()}><Icon name="spark" size={18}/>{busy?"Розраховуємо…":"Побудувати маршрут"}<Icon name="arrow" size={18}/></button>
        {busy&&<button className="text-action" onClick={()=>{request.current?.abort();setBusy(false);}}>Скасувати запит</button>}
        {!sum&&<Notice message="Установіть хоча б одну ненульову вагу."/>}
      </section>
      <section className="card map-card">
        <RouteMap points={points} variants={result?.variants} selected={selected} demo={demo} placing={placing!==null}
          onPoint={(lat,lon)=>{if(placing!==null)coords(placing,lat,lon);}} onMove={coords}/>
        <div className="map-footer"><span><Icon name={demo?"info":"car"} size={16}/>{demo?"Модель дорожньої мережі для демонстрації":"Автомобільний маршрут"}</span><span><span className="green-dot"/>{result?`${result.variants.length} ${result.variants.length===1?"варіант":"варіанти"}`:"Очікує розрахунку"}</span></div>
      </section>
    </div>
    <Notice message={message}/>
    <section className="card results-card">
      <div className="results-head"><div><h2>Порівняння маршрутів</h2><p>{result?"Оберіть варіант, щоб виділити його на карті.":"Показники з’являться після розрахунку."}</p></div>
      {variant&&<div className="actions"><button className="secondary" onClick={()=>setExporting(!exporting)}><Icon name="download" size={17}/> Експорт</button>
        {!demo&&result?.calculation_id&&<button className="primary" onClick={()=>startSave("route")}><Icon name="bookmark" size={17}/> Зберегти</button>}</div>}</div>
      {exporting&&<div className="export-options">{(result?.calculation_id||result?.saved_id?["csv","json","geojson","print"]:["json","print"]).map(kind=><button className="secondary" onClick={()=>void exportFile(kind)} key={kind}>{kind==="print"?"Друк / PDF":kind.toUpperCase()}</button>)}</div>}
      {result&&variant?<><div className="table-wrap"><table className="compare"><thead><tr><th>Варіант маршруту</th><th>Відстань</th><th>Час руху</th><th>Дані покриття</th><th>Відомі світлофори</th><th>Оцінка</th></tr></thead><tbody>
        {result.variants.map((v,i)=><tr key={i} className={i===selected?"selected":""}>
          <td><button onClick={()=>setSelected(i)} aria-pressed={i===selected}><i style={{background:colors[i]}}/>{i===0?"Рекомендований":`Альтернатива ${i}`}{i===selected&&<Icon name="check" size={16}/>}</button></td>
          <td>{format(v.km,2)} км {i!==0&&<small>{v.delta_km>0?"+":""}{format(v.delta_km,2)}</small>}</td>
          <td>{minutes(v.minutes)}</td><td>{format(v.surface_coverage*100)}%</td>
          <td>{v.signal_count|| (v.signal_coverage===1?"0":"Невідомо")}</td><td>{format(v.cost,3)}</td>
        </tr>)}
      </tbody></table></div><div className="result-foot"><Icon name="info" size={16}/><span>{result.variants.length>1?`Рекомендований варіант має найнижчу оцінку серед показаних (${format(result.variants[0].cost,3)}). `:""}{result.demo?"Навчальні дані. Геометрія умовна. ":result.notice} {result.method}.</span></div>
      <details><summary>Відрізки та повнота даних</summary><p>Джерело — {result.source}. Покриття відоме для {format(variant.surface_coverage*100)}% довжини. Позначення світлофорів доступні для {format(variant.signal_coverage*100)}% ребер.</p><ol>{variant.legs.map((leg,i)=><li key={i}>{result.points[i].name} → {result.points[i+1].name}<strong> {format(leg.km,2)} км · {minutes(leg.minutes)}</strong></li>)}</ol></details>
      </>:<div className="empty compact"><Icon name="route" size={25}/><span>Укажіть точки та натисніть «Побудувати маршрут».</span></div>}
      {!demo&&points.every(validPoint)&&sum>0&&<button className="text-action template-action" onClick={()=>startSave("template")}><Icon name="layers" size={17}/> Зберегти як шаблон</button>}
    </section>
    {editing!==null&&<PointEditor point={points[editing]} demo={demo} onChange={p=>updatePoint(editing,p)} close={()=>setEditing(null)}
      onMap={()=>{setPlacing(editing);setEditing(null);setMobile("map");}}/>}
    {saveType&&<Modal title={saveType==="route"?"Зберегти маршрут":"Зберегти шаблон"} onClose={()=>setSaveType(null)}>
      <form className="stack" onSubmit={save}><label>Назва<input value={label} maxLength={100} onChange={e=>setLabel(e.target.value)} required/></label><Notice message={message}/><button className="primary">Зберегти</button></form></Modal>}
  </section>;
}
