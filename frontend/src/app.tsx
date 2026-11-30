import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Icon } from "./icons";
import { RouteMap } from "./map";
import { Modal, Notice, Planner } from "./planner";
import { api, colors, download, draftKey, err, format, go, json, minutes, offline, profiles, routePath, scenarios, setToken, token } from "./model";
import type { Item, Result, User } from "./model";

const links=[
  ["/plan","map","Планувальник"],["/routes","bookmark","Збережені"],["/history","clock","Історія"],
  ["/templates","layers","Шаблони"],["/analytics","chart","Аналітика"],
];
const titleFor=(path:string)=>links.find(([key])=>path===key)?.[2]||"Планувальник";
const day=(value:string)=>new Intl.DateTimeFormat("uk-UA",{dateStyle:"medium"}).format(new Date(value));
const defaultFields={name:"",email:"",password:""};

function Logo(){return <a className="logo" href="#/"><span><Icon name="route" size={24}/></span>Volunteer<b>Route</b></a>;}
function Landing(){
  return <><section className="hero"><div className="hero-content"><div className="mini-tag"><Icon name="pin" size={16}/> Маршрути Україною</div>
    <h1>Плануйте доставку допомоги з урахуванням <em>ваших пріоритетів.</em></h1>
    <p>Додайте зупинки, налаштуйте критерії й порівняйте автомобільні маршрути на карті.</p>
    <div className="actions"><a className="primary" href="#/demo">Відкрити демонстрацію <Icon name="arrow" size={18}/></a><a className="secondary" href="#/login">Увійти</a></div></div>
    <div className="hero-visual"><HeroMap/></div></section>
    <section className="feature-grid">
      {[["map","Зупинки на одному маршруті","Задавайте початок, фініш і до десяти проміжних точок."],
        ["sliders","Власні критерії","Обирайте вагу відстані, часу, покриття й відомих світлофорів."],
        ["chart","Порівняння варіантів","Переглядайте альтернативи й повноту даних перед збереженням."]]
      .map(([icon,title,text])=><article className="card feature" key={title}><span className="square-icon"><Icon name={icon}/></span><h2>{title}</h2><p>{text}</p></article>)}
    </section></>;
}
function HeroMap(){
  const [data,setData]=useState<Result>();
  useEffect(()=>{api<Result>("/demo/calculate",json("POST",{points:scenarios.city,weights:profiles.volunteer.weights,profile:"volunteer"})).then(setData).catch(()=>{});},[]);
  return <div className="hero-map-frame"><div className="hero-map-top"><Icon name="map" size={18}/> Планування доставки <span><i className="green-dot"/> Дніпро</span></div>
    <RouteMap demo points={scenarios.city} variants={data?.variants} interactive={false}/>
    <div className="hero-map-bottom"><Icon name="info" size={16}/> Навчальна схема</div></div>;
}
function Auth({mode,onUser}: {mode:string;onUser:(u:User)=>void}) {
  const [fields,setFields]=useState(defaultFields),[message,setMessage]=useState(""),[busy,setBusy]=useState(false);
  const resetToken=new URLSearchParams(location.hash.split("?")[1]).get("token");
  const register=mode==="register",recover=mode==="recover",reset=mode==="reset";
  const title=register?"Створити обліковий запис":recover?"Відновити доступ":reset?"Установити новий пароль":"Увійти до VolunteerRoute";
  async function submit(e:FormEvent){
    e.preventDefault();setBusy(true);setMessage("");
    try {
      const result=await api<{user?:User;token?:string}>("/auth/"+mode,json("POST",reset?{password:fields.password,token:resetToken}:fields));
      if(result.user&&result.token){setToken(result.token);onUser(result.user);go("/plan");}
      else if(reset)go("/login");
      else setMessage("Якщо з цією адресою є обліковий запис, посилання надійде на пошту.");
    } catch(e){setMessage(err(e));}finally{setBusy(false);}
  }
  return <section className="auth card"><span className="square-icon"><Icon name="user"/></span><h1>{title}</h1>
    <p>{register?"Зберігайте власні маршрути та повертайтеся до них із кабінету.":recover?"Введіть електронну адресу вашого облікового запису.":"Плануйте та зберігайте маршрути у своєму кабінеті."}</p>
    {offline&&<Notice message="Для входу потрібен сервер. У цьому файлі доступні навчальний планувальник і аналітика."/>}
    <form className="stack" onSubmit={submit}>
      {register&&<label>Ім’я<input required maxLength={100} autoComplete="name" value={fields.name} onChange={e=>setFields({...fields,name:e.target.value})}/></label>}
      {!reset&&<label>Електронна пошта<input required maxLength={254} type="email" autoComplete="email" value={fields.email} onChange={e=>setFields({...fields,email:e.target.value})}/></label>}
      {!recover&&<label>Пароль<input required type="password" minLength={register||reset?12:undefined} maxLength={128} autoComplete={register||reset?"new-password":"current-password"} value={fields.password} onChange={e=>setFields({...fields,password:e.target.value})}/>
        {(register||reset)&&<small>Щонайменше 12 символів.</small>}</label>}
      <Notice message={message}/><button className="primary" disabled={busy||offline}>{busy?"Зачекайте…":register?"Зареєструватися":recover?"Надіслати посилання":reset?"Зберегти пароль":"Увійти"}<Icon name="arrow" size={17}/></button>
    </form>
    <div className="auth-links"><a href={register||recover||reset?"#/login":"#/register"}>{register||recover||reset?"Повернутися до входу":"Створити обліковий запис"}</a>{mode==="login"&&<a href="#/recover">Забули пароль?</a>}</div>
  </section>;
}
function About({privacy}: {privacy:boolean}) {
  return <section className="page-copy card"><h1>{privacy?"Конфіденційність":"Про систему"}</h1>
    {privacy?<><p>Для створення облікового запису система зберігає ім’я, електронну адресу та хеш пароля. Ваші маршрути, шаблони та історія розрахунків доступні лише у вашому кабінеті.</p>
      <p>Пошук і розрахунок можуть передавати адресний запит або координати налаштованим постачальникам геокодування й маршрутизації. Картографічний сервер отримує запити на фрагменти карти. Не вводьте конфіденційні адреси в демонстрацію.</p>
      <p>Сесію можна завершити через вихід. Видалити обліковий запис і його записи можна в налаштуваннях профілю.</p></>:
      <><p>VolunteerRoute — система планування автомобільних маршрутів для волонтерських центрів України. Розрахунок підтримує початок, фініш та до десяти зупинок у заданому порядку.</p>
      <h2>Як формується рекомендація</h2><p>Відстань, орієнтовний час, тип покриття та відомі світлофори отримують ваги. Система порівнює доступні маршрути за сумарною оцінкою й показує повноту картографічних даних.</p>
      <h2>Дорожні дані</h2><p>Тип покриття описує матеріал за картографічними даними. Перед виїздом перевірте актуальні перекриття, дорожні умови та безпекову інформацію.</p>
      <a className="secondary" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">Джерело даних OpenStreetMap <Icon name="external" size={16}/></a></>}
  </section>;
}
function Account({user,onUser}:{user:User;onUser:(u:User|null)=>void}) {
  const [name,setName]=useState(user.name),[profile,setProfile]=useState(user.profile);
  const [message,setMessage]=useState(""),[remove,setRemove]=useState(false),[password,setPassword]=useState("");
  async function save(e:FormEvent){e.preventDefault();try{onUser(await api<User>("/users/me",json("PATCH",{name,profile})));setMessage("Налаштування збережено.");}catch(e){setMessage(err(e));}}
  async function erase(e:FormEvent){e.preventDefault();try{await api("/users/me",json("DELETE",{password}));setToken(null);onUser(null);go("/");}catch(e){setMessage(err(e));}}
  return <section className="page-copy card"><h1>Особистий кабінет</h1><form className="stack" onSubmit={save}><label>Ім’я<input value={name} onChange={e=>setName(e.target.value)} required maxLength={100}/></label>
    <label>Електронна пошта<input readOnly value={user.email}/></label>
    <label>Стандартний профіль<select value={profile} onChange={e=>setProfile(e.target.value)}>{Object.entries(profiles).filter(([k])=>k!=="custom").map(([k,p])=><option value={k} key={k}>{p.name}</option>)}</select></label>
    <Notice message={message}/><button className="primary">Зберегти зміни</button></form>
    <div className="account-foot"><a href="#/privacy">Політика конфіденційності</a><button className="secondary danger" onClick={()=>{setRemove(true);setMessage("");}}>Видалити обліковий запис</button></div>
    {remove&&<Modal title="Видалити обліковий запис?" onClose={()=>setRemove(false)}><form className="stack" onSubmit={erase}><p>Маршрути, шаблони та історію буде видалено разом з обліковим записом.</p><label>Поточний пароль<input type="password" required value={password} onChange={e=>setPassword(e.target.value)}/></label><Notice message={message}/><button className="primary danger-fill">Підтвердити видалення</button></form></Modal>}
  </section>;
}
function Collection({path}: {path:string}) {
  const [rows,setRows]=useState<Item[]>([]),[total,setTotal]=useState(0),[offset,setOffset]=useState(0);
  const [search,setSearch]=useState(""),[query,setQuery]=useState(""),[sort,setSort]=useState("newest"),[profile,setProfile]=useState(""),[date,setDate]=useState("");
  const [loading,setLoading]=useState(true),[message,setMessage]=useState(""),[refresh,setRefresh]=useState(0);
  const [action,setAction]=useState<{kind:"rename"|"delete"; item:Item}|null>(null),[title,setTitle]=useState("");
  useEffect(()=>{
    const controller=new AbortController();setLoading(true);setMessage("");
    api<{items:Item[];total:number}>(path+"?"+new URLSearchParams({q:query,sort,profile,from:date,to:date,offset:String(offset)}),{signal:controller.signal})
      .then(r=>{setRows(r.items);setTotal(r.total);}).catch(e=>{if(!controller.signal.aborted)setMessage(err(e));})
      .finally(()=>{if(!controller.signal.aborted)setLoading(false);});
    return ()=>controller.abort();
  },[path,query,sort,profile,date,offset,refresh]);
  function open(item:Item,recalculate=false){
    const {payload}=item;
    if(path==="/history")payload.calculation_id=item.id;
    if(path==="/routes")payload.saved_id=item.id;
    sessionStorage.setItem(draftKey,JSON.stringify({draft:{points:payload.points,weights:payload.weights,profile:payload.profile},result:recalculate?undefined:payload.variants?payload:undefined}));go("/plan");
  }
  async function modify(e:FormEvent){
    e.preventDefault();if(!action)return;
    try{await api(path+"/"+action.item.id,json(action.kind==="rename"?"PATCH":"DELETE",action.kind==="rename"?{title}:undefined));setAction(null);setRefresh(refresh+1);}
    catch(e){setMessage(err(e));}
  }
  async function duplicate(item:Item){try{await api(path+"/"+item.id+"/duplicate",json("POST"));setRefresh(refresh+1);}catch(e){setMessage(err(e));}}
  async function exportRoute(item:Item,kind:string){try{download("volunteer-route."+kind,await api(path+"/"+item.id+"/export?format="+kind));}catch(e){setMessage(err(e));}}
  return <section><div className="page-head"><div><div className="breadcrumb">Особистий кабінет</div><h1>{titleFor(path)}</h1><p>{path==="/history"?"Переглядайте попередні розрахунки та використовуйте їхні параметри.":path==="/routes"?"Відкривайте й експортуйте маршрути, які ви зберегли.":"Використовуйте збережені точки та критерії для повторних поїздок."}</p></div><a href="#/plan" className="primary"><Icon name="plus" size={17}/> Планувальник</a></div>
    <div className="card collection"><form className="filters" onSubmit={e=>{e.preventDefault();setOffset(0);setQuery(search);}}><label>Назва<input placeholder="Знайти маршрут" value={search} onChange={e=>setSearch(e.target.value)}/></label><button className="secondary"><Icon name="search" size={17}/> Пошук</button>
      <label>Профіль<select value={profile} onChange={e=>{setProfile(e.target.value);setOffset(0);}}><option value="">Усі профілі</option>{Object.entries(profiles).map(([k,p])=><option value={k} key={k}>{p.name}</option>)}</select></label>
      <label>Дата<input type="date" value={date} onChange={e=>{setDate(e.target.value);setOffset(0);}}/></label>
      <label>Сортування<select value={sort} onChange={e=>{setSort(e.target.value);setOffset(0);}}><option value="newest">Спочатку нові</option><option value="oldest">Спочатку давні</option></select></label></form>
    <Notice message={message}/>
    {loading?<div className="empty" role="status">Завантажуємо…</div>:rows.length===0?<div className="empty"><Icon name="bookmark" size={30}/> Немає записів за цими умовами.</div>:
      <div className="table-wrap"><table className="compare"><thead><tr><th>Назва</th><th>Профіль</th><th>Дата</th><th>Дії</th></tr></thead><tbody>{rows.map(item=><tr key={item.id}>
        <td><button onClick={()=>open(item)}>{item.title}<Icon name="chevron" size={16}/></button></td><td>{profiles[item.profile]?.name}</td><td>{day(item.created)}</td>
        <td><div className="row-actions"><button className="text-action" onClick={()=>open(item,true)}>Параметри</button>{path!=="/history"&&<>
          <button className="text-action" onClick={()=>{setAction({kind:"rename",item});setTitle(item.title);}}>Перейменувати</button>
          <button className="text-action" onClick={()=>void duplicate(item)}>Дублювати</button>
          <button className="text-action danger" onClick={()=>setAction({kind:"delete",item})}>Видалити</button></>}
          {path!=="/templates"&&<label className="row-export"><span className="sr-only">Експорт {item.title}</span><select value="" onChange={e=>void exportRoute(item,e.target.value)}><option value="" disabled>Експорт</option><option value="csv">CSV</option><option value="json">JSON</option><option value="geojson">GeoJSON</option></select></label>}</div></td></tr>)}</tbody></table></div>}
    <div className="pagination"><span>{total?offset+1:0}–{Math.min(total,offset+20)} із {total}</span><button className="secondary" disabled={offset===0} onClick={()=>setOffset(offset-20)}>Назад</button><button className="secondary" disabled={offset+20>=total} onClick={()=>setOffset(offset+20)}>Далі</button></div></div>
    {action&&<Modal title={action.kind==="rename"?"Перейменувати":"Видалити запис?"} onClose={()=>setAction(null)}><form className="stack" onSubmit={modify}>
      {action.kind==="rename"?<label>Назва<input value={title} onChange={e=>setTitle(e.target.value)} maxLength={100} required/></label>:<p>{action.item.title}</p>}
      <button className={"primary "+(action.kind==="delete"?"danger-fill":"")}>{action.kind==="rename"?"Зберегти":"Видалити"}</button></form></Modal>}
  </section>;
}
type Stats={count:number;km:number;minutes:number;average:number;alternative_count:number;by_day:Record<string,number>;by_profile:Record<string,number>};
const zero:Stats={count:0,km:0,minutes:0,average:0,alternative_count:0,by_day:{},by_profile:{}};
function Analytics({demo=false}:{demo?:boolean}) {
  const [period,setPeriod]=useState("30"),[stats,setStats]=useState<Stats>(zero),[message,setMessage]=useState("");
  useEffect(()=>{
    const controller=new AbortController();setMessage("");
    if(demo){
      const samples=Object.entries(scenarios).map(([key,points])=>{
        const profile=key==="city"?"volunteer":"fast";
        return api<Result>("/demo/calculate",{...json("POST",{points,weights:profiles[profile].weights,profile}),signal:controller.signal});
      });
      Promise.all(samples).then(records=>{
        const km=records.reduce((s,r)=>s+r.variants[0].km,0);
        setStats({count:records.length,km,average:km/records.length,minutes:records.reduce((s,r)=>s+r.variants[0].minutes,0),
          alternative_count:records.reduce((s,r)=>s+r.variants.length-1,0),by_day:{"2026-11-28":1,"2026-11-29":1},
          by_profile:Object.fromEntries(records.map(r=>[r.profile,1]))});
      }).catch(e=>{if(!controller.signal.aborted)setMessage(err(e));});
    }else api<Stats>("/analytics?days="+period,{signal:controller.signal}).then(setStats).catch(e=>{if(!controller.signal.aborted)setMessage(err(e));});
    return ()=>controller.abort();
  },[period,demo]);
  const series=Object.entries(stats.by_day), profileSeries=Object.entries(stats.by_profile);
  const max=Math.max(1,...series.map(([,v])=>v));
  const cards=[["route","Побудовані маршрути",format(stats.count)],["road","Запланована відстань",format(stats.km)+" км"],
    ["clock","Розрахунковий час",minutes(stats.minutes)],["map","Середня довжина",format(stats.average)+" км"]];
  return <section><div className="page-head"><div><div className="breadcrumb">{demo?"Демонстрація":"Особистий кабінет"}</div>
    <h1>Аналітика маршрутів</h1><p>{demo?"Два навчальні розрахунки для демонстрації звіту.":"Показники з історії ваших розрахунків."}</p></div>
    {!demo&&<label className="scenario-control"><Icon name="clock" size={17}/><select aria-label="Період аналітики" value={period} onChange={e=>setPeriod(e.target.value)}>{[7,30,90,365].map(days=><option value={days} key={days}>{days} днів</option>)}</select></label>}</div>
    <Notice message={message}/>
    <div className="metrics">{cards.map(([icon,label,value])=><div className="card metric" key={label}><span className="square-icon"><Icon name={icon} size={20}/></span><p>{label}</p><strong>{value}</strong></div>)}</div>
    <div className="analytics-grid"><section className="card chart-card"><h2>Динаміка розрахунків</h2>
      {series.length?<div className="bars" role="img" aria-label={series.map(([k,v])=>`${day(k)} — ${v}`).join(", ")}>{series.slice(-30).map(([k,v])=><div key={k}><strong>{v}</strong><span className="vertical-bar" style={{height:`${v/max*120}px`}}/><small>{k.slice(8)}.{k.slice(5,7)}</small></div>)}</div>:<div className="empty">Розрахунків за цей період ще немає.</div>}</section>
      <section className="card chart-card"><h2>Профілі оптимізації</h2>{profileSeries.length?<div className="horizontal-bars">{profileSeries.map(([k,v],i)=><div key={k}><span>{profiles[k]?.name||k}</span><strong>{v}</strong><div><i style={{width:`${v/stats.count*100}%`,background:colors[i%colors.length]}}/></div></div>)}</div>:<div className="empty">Даних ще немає.</div>}</section>
      <section className="card chart-card"><h2>Порівняння результатів</h2><p className="muted">Знайдені альтернативи за обраний період</p><strong className="big">{stats.alternative_count}</strong></section></div>
  </section>;
}
function Admin(){
  type Overview={users:Pick<User,"id"|"name"|"role"|"status">[];stats:{kind:string;total:number}[];events:{created:string;event:string}[];routing:boolean;geocoding:boolean};
  const [info,setInfo]=useState<Overview>(),[message,setMessage]=useState("");
  function load(){api<Overview>("/admin/overview").then(setInfo).catch(e=>setMessage(err(e)));}
  useEffect(load,[]);
  async function update(id:string,status:string){try{await api("/admin/users/"+id,json("PATCH",{status}));load();}catch(e){setMessage(err(e));}}
  return <section className="card page-copy"><h1>Адміністрування</h1><Notice message={message}/>{info&&<>
    <p>Рушій маршрутизації <strong>{info.routing?"налаштовано":"очікує налаштування"}</strong>. Геокодування <strong>{info.geocoding?"налаштовано":"очікує налаштування"}</strong>.</p>
    <p>{info.stats.map(s=>`${s.kind} — ${s.total}`).join(" · ")}</p>
    <ul className="admin-users">{info.users.map(u=><li key={u.id}><span>{u.name} · {u.status==="active"?"активний":"призупинений"}</span>{u.role!=="admin"&&<button className="secondary" onClick={()=>void update(u.id,u.status==="active"?"suspended":"active")}>{u.status==="active"?"Призупинити":"Активувати"}</button>}</li>)}</ul>
    <h2>Технічні події</h2>{info.events.length?<ul>{info.events.map(({created,event},i)=><li key={i}>{new Date(created).toLocaleString("uk-UA")} · {event==="internal"?"Внутрішня помилка":"Сервіс недоступний"}</li>)}</ul>:<p className="muted">Записів немає.</p>}</>}</section>;
}
const PUBLIC=new Set(["/","/login","/register","/recover","/reset","/about","/privacy","/demo","/demo/analytics"]);
export function App(){
  const [path,setPath]=useState(routePath),[user,setUser]=useState<User|null>(null),[checking,setChecking]=useState(Boolean(token()));
  const [dark,setDark]=useState(localStorage.getItem("volunteer-route-theme")==="dark"),[nav,setNav]=useState(false);
  useEffect(()=>{
    function change(){setPath(routePath());setNav(false);window.scrollTo(0,0);}
    window.addEventListener("hashchange",change);return ()=>window.removeEventListener("hashchange",change);
  },[]);
  useEffect(()=>{document.documentElement.dataset.theme=dark?"dark":"light";localStorage.setItem("volunteer-route-theme",dark?"dark":"light");},[dark]);
  useEffect(()=>{if(token())api<User>("/users/me").then(setUser).catch(()=>setToken(null)).finally(()=>setChecking(false));},[]);
  useEffect(()=>{if(!checking&&!user&&!PUBLIC.has(path))go("/login");},[checking,user,path]);
  async function logout(){try{await api("/auth/logout",json("POST"));}finally{setToken(null);setUser(null);sessionStorage.removeItem(draftKey);go("/");}}
  const workspace=!PUBLIC.has(path)||path.startsWith("/demo"),demo=path.startsWith("/demo");
  const visibleLinks=links.map(([p,label,text])=>[demo&&p==="/plan"?"/demo":demo&&p==="/analytics"?"/demo/analytics":p,label,text])
    .filter(([p])=>!demo||p.startsWith("/demo"));
  const toggler=<button className="icon-btn theme" aria-label={dark?"Увімкнути світлу тему":"Увімкнути темну тему"} onClick={()=>setDark(!dark)}><Icon name={dark?"sun":"moon"} size={19}/></button>;
  let content;
  if(path==="/")content=<Landing/>;
  else if(path==="/demo")content=<Planner key="demo" demo/>;
  else if(path==="/demo/analytics")content=<Analytics key="demo" demo/>;
  else if(path==="/about"||path==="/privacy")content=<About privacy={path==="/privacy"}/>;
  else if(["/login","/register","/recover","/reset"].includes(path))content=<Auth key={path} mode={path.slice(1)} onUser={setUser}/>;
  else if(checking)content=<div className="empty" role="status">Перевіряємо сесію…</div>;
  else if(user){
    if(path==="/plan")content=<Planner key={user.id} user={user} demo={false}/>;
    else if(["/routes","/templates","/history"].includes(path))content=<Collection key={path} path={path}/>;
    else if(path==="/analytics")content=<Analytics key="private"/>;
    else if(path==="/account")content=<Account user={user} onUser={setUser}/>;
    else if(path==="/admin"&&user.role==="admin")content=<Admin/>;
    else content=<div className="empty">Сторінка недоступна. <a href="#/plan">До планувальника</a></div>;
  }
  return workspace?<div className="shell">
    <a className="skip" href="#main" onClick={e=>{e.preventDefault();document.querySelector<HTMLElement>("#main")?.focus();}}>До основного вмісту</a>
    <aside className={"sidebar "+(nav?"open":"")}><Logo/><div className="nav-group"><div className="nav-caption">Робочий простір</div><nav aria-label="Робочий простір">
      {visibleLinks.map(([p,label,text])=><a key={p} className={path===p?"current":""} aria-current={path===p?"page":undefined} href={"#"+p}><Icon name={label}/>{text}</a>)}
      {user?.role==="admin"&&!demo&&<a href="#/admin" className={path==="/admin"?"current":""}><Icon name="shield"/> Адміністрування</a>}</nav></div>
      <div className="sidebar-bottom"><a href="#/about"><Icon name="info" size={19}/> Про систему</a><a href="#/privacy"><Icon name="shield" size={19}/> Конфіденційність</a></div></aside>
    <div className="workspace"><header className="topbar"><button className="icon-btn nav-toggle" aria-label="Меню" aria-expanded={nav} onClick={()=>setNav(!nav)}><Icon name={nav?"x":"menu"}/></button><span className="workspace-name">VolunteerRoute <i/> Україна</span>
      <div className="top-actions">{demo&&<span className="demo-tag"><i/> Демонстрація</span>}{toggler}
        {user?<><a className="account-link" href="#/account"><span className="avatar">{user.name.slice(0,1).toUpperCase()}</span><span>{user.name}<small>Мій кабінет</small></span></a><button className="icon-btn" onClick={()=>void logout()} aria-label="Вийти"><Icon name="logout" size={19}/></button></>:<a className="secondary top-login" href="#/login">Увійти <Icon name="arrow" size={16}/></a>}</div></header>
      <main id="main" tabIndex={-1}>{content}</main><footer className="footer"><span>VolunteerRoute</span><a href="#/privacy">Конфіденційність</a></footer></div>
    </div>:<div className="public-shell"><header className="public-header"><Logo/><nav aria-label="Головне меню"><a href="#/about">Про систему</a>{toggler}<a className="secondary" href={user?"#/plan":"#/login"}>{user?"Мій кабінет":"Увійти"}</a></nav></header>
      <main>{content}</main><footer className="footer"><span>VolunteerRoute</span><a href="#/privacy">Конфіденційність</a></footer></div>;
}
