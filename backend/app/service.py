"""Application services. Every private lookup is scoped to the session owner."""
import base64
import csv
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
import hmac
import io
import json
import math
import os
from pathlib import Path
import re
import secrets
from threading import BoundedSemaphore, Lock
import time
from urllib.parse import urlencode
from uuid import uuid4

from .db import DB
from .routing import PROFILES, NoRoute, ProviderUnavailable, calculate, fetch_json, load_graph, normalize

FIXTURE = Path(__file__).resolve().parents[2]/"data"/"fixtures"/"demo.json"

class Error(Exception):
    def __init__(self,status,message):
        self.status,self.message=status,message
        super().__init__(message)

def check(ok, message, status=422):
    if not ok:
        raise Error(status,message)

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

def password_hash(password,salt=None):
    salt = salt or secrets.token_hex(16)
    key = hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1)
    return salt+"$"+base64.b64encode(key).decode()

DUMMY = password_hash("unused")
def new_password(value):
    check(isinstance(value,str) and 12 <= len(value) <= 128,"Пароль має містити від 12 до 128 символів.")
    return password_hash(value)

def name(value, limit=100):
    check(isinstance(value,str) and 0<len(value.strip())<=limit,"Перевірте назву або текстове поле.")
    return value.strip()

def private_user(row):
    return {key:row[key] for key in ("id","email","name","role","profile","status")}

def points_from(raw):
    check(isinstance(raw,list) and 2<=len(raw)<=12,"Додайте початок, фініш і до 10 проміжних точок.")
    points=[]
    for item in raw:
        check(isinstance(item,dict),"Некоректна точка доставки.")
        lat,lon = item.get("lat"),item.get("lon")
        check(type(lat) in (int,float) and type(lon) in (int,float) and
              44<=lat<=53 and 22<=lon<=41,"Координати мають бути в межах охоплення України.")
        points.append({"lat":lat,"lon":lon,"name":name(item.get("name","Точка")),
                       "address":str(item.get("address",""))[:350],"note":str(item.get("note",""))[:500]})
    check(all((a["lat"],a["lon"]) != (b["lat"],b["lon"]) for a,b in zip(points,points[1:])),
          "Сусідні точки мають відрізнятися.")
    return points

@lru_cache(maxsize=200)
def cached_geocode(url, querystring):
    return fetch_json(url+"?"+querystring)

def serialized(row):
    return {**dict(row),"payload":json.loads(row["payload"])}

def download(item,fmt):
    record=item["payload"]
    variant=record["variants"][record.get("selected",0)]
    if fmt=="geojson":
        lines=variant.get("lines",[variant["shape"]])
        geometry={"type":"LineString","coordinates":lines[0]} if len(lines)==1 else {"type":"MultiLineString","coordinates":lines}
        features=[{"type":"Feature","geometry":geometry,
                   "properties":{k:v for k,v in variant.items() if k not in ("shape","lines")}}]
        features.extend({"type":"Feature","geometry":{"type":"Point","coordinates":[p["lon"],p["lat"]]},
                         "properties":{k:v for k,v in p.items() if k not in ("lat","lon")}} for p in record["points"])
        return {"type":"FeatureCollection","features":features,"weights":record["weights"],
                "notice":record["notice"],"source":record["source"]}
    if fmt=="csv":
        output=io.StringIO()
        writer=csv.writer(output)
        def cell(text):
            return "'"+text if str(text).lstrip().startswith(("=","+","-","@")) else text
        writer.writerow(["Назва","Адреса","Широта","Довгота","Примітка"])
        for p in record["points"]:
            writer.writerow([cell(p["name"]),cell(p["address"]),p["lat"],p["lon"],cell(p["note"])])
        writer.writerow([])
        writer.writerow(["Км","Хв","Відомі світлофори","Повнота покриття","Повнота даних про світлофори","Оцінка"])
        writer.writerow([variant[k] for k in ("km","minutes","signal_count","surface_coverage","signal_coverage","cost")])
        writer.writerow(["Ваги",*record["weights"]])
        writer.writerow(["Джерело",record["source"]])
        writer.writerow(["Примітка",record["notice"]])
        return output.getvalue()
    check(fmt=="json","Невідомий формат експорту.")
    return record

ITEM_COLUMNS="id,owner,kind,title,profile,created,payload"

class Service:
    def __init__(self, db=None):
        self.db=db or DB()
        self.db.migrate()
        self.limits={}
        self.lock=Lock()
        self.geo_lock=Lock()
        self.geo_previous=-10.0
        self.capacity=BoundedSemaphore(2)

    def throttle(self,key,limit,period=60):
        stamp=time.monotonic()
        with self.lock:
            if len(self.limits)>4096:
                self.limits={k:v for k,v in self.limits.items() if v[0]>stamp}
            end,amount=self.limits.get(key,(0,0))
            if end<=stamp:
                end,amount=stamp+period,0
            check(amount<limit,"Забагато запитів. Спробуйте пізніше.",429)
            self.limits[key]=(end,amount+1)

    def get_user(self,token):
        check(token,"Увійдіть до облікового запису.",401)
        with self.db.connect() as q:
            row=q("""SELECT users.* FROM users JOIN sessions ON users.id=sessions.owner
                      WHERE sessions.token=? AND expires>? AND status='active'""",(digest(token),int(time.time()))).fetchone()
        check(row,"Сесія завершилася. Увійдіть ще раз.",401)
        return private_user(row)

    def session(self,q,user_id):
        token=secrets.token_urlsafe(32)
        q("DELETE FROM sessions WHERE owner=? AND expires<=?",(user_id,int(time.time())))
        q("INSERT INTO sessions(token,owner,expires) VALUES(?,?,?)",(digest(token),user_id,int(time.time())+86400))
        return token

    def auth(self,action,body):
        email=str(body.get("email","")).strip().lower()
        if action=="reset":
            token=digest(str(body.get("token","")))
            password=new_password(body.get("password"))
            with self.db.connect() as q:
                row=q("DELETE FROM resets WHERE token=? AND expires>? RETURNING owner",(token,int(time.time()))).fetchone()
                check(row,"Посилання недійсне або термін його дії завершився.",400)
                q("UPDATE users SET password=? WHERE id=?",(password,row["owner"]))
                q("DELETE FROM sessions WHERE owner=?",(row["owner"],))
            return {"ok":True}
        check(len(email)<=254 and re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email),"Введіть коректну електронну адресу.")
        if action=="register":
            user_id=str(uuid4())
            password=new_password(body.get("password"))
            with self.db.connect() as q:
                row=q("""INSERT INTO users(id,email,name,password) VALUES(?,?,?,?)
                         ON CONFLICT(email) DO NOTHING RETURNING *""",(user_id,email,name(body.get("name")),password)).fetchone()
                check(row,"Реєстрація з цією адресою недоступна.",409)
                return {"user":private_user(row),"token":self.session(q,user_id)}
        if action=="recover":
            key,sender,base=(os.getenv(n) for n in ("RESEND_API_KEY","MAIL_FROM","PUBLIC_WEB_URL"))
            check(key and sender and base,"Відновлення електронною поштою ще не налаштоване.",503)
            token=secrets.token_urlsafe(32)
            with self.db.connect() as q:
                row=q("SELECT id FROM users WHERE email=? AND status='active'",(email,)).fetchone()
                if row:
                    q("DELETE FROM resets WHERE owner=? OR expires<=?",(row["id"],int(time.time())))
                    q("INSERT INTO resets VALUES(?,?,?)",(digest(token),row["id"],int(time.time())+1800))
            if row:
                link=base.rstrip("/")+"/#/reset?token="+token
                try:
                    fetch_json("https://api.resend.com/emails",{"from":sender,"to":[email],
                               "subject":"Відновлення доступу до VolunteerRoute","text":"Відкрийте посилання протягом 30 хвилин: "+link},
                               {"Authorization":"Bearer "+key})
                except (NoRoute,ProviderUnavailable):
                    raise Error(503,"Не вдалося надіслати лист. Спробуйте пізніше.") from None
            return {"ok":True}
        check(action=="login","Невідома дія.",404)
        password=body.get("password")
        check(isinstance(password,str) and len(password)<=128,"Перевірте пароль.")
        with self.db.connect() as q:
            row=q("SELECT * FROM users WHERE email=?",(email,)).fetchone()
            stored=row["password"] if row else DUMMY
            valid=hmac.compare_digest(password_hash(password,stored.split("$",1)[0]),stored)
            check(row and valid and row["status"]=="active","Невірна адреса або пароль.",401)
            return {"user":private_user(row),"token":self.session(q,row["id"])}

    def item(self,q,user,kind,item_id):
        row=q(f"SELECT {ITEM_COLUMNS} FROM items WHERE id=? AND owner=? AND kind=?",(item_id,user,kind)).fetchone()
        check(row,"Запис не знайдено.",404)
        return serialized(row)

    def insert(self,q,user,kind,title,profile,payload):
        item_id=str(uuid4())
        q(f"INSERT INTO items ({ITEM_COLUMNS}) VALUES(?,?,?,?,?,?,?)",
          (item_id,user,kind,title,profile,now(),json.dumps(payload,ensure_ascii=False)))
        if self.db.postgres and kind in ("route","history"):
            variant=payload["variants"][payload.get("selected",0)]
            geometry={"type":"MultiLineString","coordinates":variant.get("lines",[variant["shape"]])}
            q("UPDATE items SET route_geometry=ST_SetSRID(ST_GeomFromGeoJSON(?),4326) WHERE id=?",
              (json.dumps(geometry),item_id))
        return self.item(q,user,kind,item_id)

    def records(self,q,user,kind,args):
        sort="ASC" if args.get("sort")=="oldest" else "DESC"
        clauses=["owner=?","kind=?"]
        params=[user,kind]
        for key,expr in (("profile","profile=?"),("from","substr(created,1,10)>=?"),("to","substr(created,1,10)<=?")):
            if args.get(key):
                clauses.append(expr)
                params.append(args[key])
        if args.get("q"):
            clauses.append("LOWER(title) LIKE ?")
            params.append("%"+args["q"].lower()[:100]+"%")
        where=" AND ".join(clauses)
        count=q("SELECT COUNT(*) AS total FROM items WHERE "+where,params).fetchone()["total"]
        offset=int(args.get("offset","0"))
        check(0<=offset<=100000,"Некоректна сторінка.")
        rows=q(f"SELECT {ITEM_COLUMNS} FROM items WHERE {where} ORDER BY created {sort}, id {sort} LIMIT 20 OFFSET ?",(*params,offset))
        return {"items":[serialized(row) for row in rows],"total":count}

    def geocode(self,action,args):
        base=os.getenv("GEOCODER_URL","").rstrip("/")
        check(base or os.getenv("HEIGIT_API_KEY"),"Пошук адрес ще не налаштовано. Укажіть координати на карті.",503)
        if action=="search":
            query={"q":name(args.get("q"),180),"countrycodes":"ua","limit":"6","format":"jsonv2","accept-language":"uk"}
        else:
            lat,lon=float(args.get("lat","nan")),float(args.get("lon","nan"))
            check(math.isfinite(lat) and math.isfinite(lon) and 44<=lat<=53 and 22<=lon<=41,"Точка поза межами охоплення.")
            query={"lat":lat,"lon":lon,"format":"jsonv2","accept-language":"uk"}
        if not base:
            from .heigit import geocode
            return geocode(action, query)
        with self.geo_lock:
            time.sleep(max(0,1-(time.monotonic()-self.geo_previous)))
            result=cached_geocode(base+"/"+action,urlencode(query))
            self.geo_previous=time.monotonic()
        rows=result if action=="search" else [result]
        return [{"name":r.get("name") or r["display_name"].split(",")[0],"address":r["display_name"],
                 "lat":float(r["lat"]),"lon":float(r["lon"])} for r in rows if "lat" in r and "display_name" in r]

    def route_calculation(self,body,owner=None,demo=False):
        points,weights=points_from(body.get("points")),body.get("weights")
        check(isinstance(weights,list),"Передайте вагові коефіцієнти.")
        normalize(weights)
        profile=str(body.get("profile","custom"))
        check(profile in PROFILES or profile=="custom","Невідомий профіль.")
        check(self.capacity.acquire(blocking=False),"Рушій зайнятий. Спробуйте ще раз.",429)
        try:
            result=calculate(points,weights,graph=load_graph(str(FIXTURE)) if demo else None,demo=demo)
        finally:
            self.capacity.release()
        result["profile"]=profile
        if owner:
            with self.db.connect() as q:
                record=self.insert(q,owner,"history",points[0]["name"]+" → "+points[-1]["name"],profile,result)
            result["calculation_id"]=record["id"]
        return result

    def dispatch(self,method,path,args,body,token,ip):
        if path=="/health" and method=="GET":
            with self.db.connect() as q:
                q("SELECT 1").fetchone()
            return {"status":"ok","routing_configured":bool(os.getenv("ROUTING_GRAPH") or os.getenv("VALHALLA_URL") or os.getenv("HEIGIT_API_KEY")),
                    "geocoding_configured":bool(os.getenv("GEOCODER_URL") or os.getenv("HEIGIT_API_KEY"))}
        parts=path.strip("/").split("/")
        check(parts[:2]==["api","v1"] and len(parts)>2,"Сторінку не знайдено.",404)
        path=parts[2:]
        if path==["profiles"] and method=="GET":
            return {key:{"title":label,"weights":weights} for key,(label,weights) in PROFILES.items()}
        if path==["demo","calculate"] and method=="POST":
            self.throttle((ip,"demo"),18)
            return self.route_calculation(body,demo=True)
        if len(path)==2 and path[0]=="auth" and path[1]!="logout" and method=="POST":
            self.throttle((ip,"auth"),14)
            return self.auth(path[1],body)
        user=self.get_user(token)
        owner=user["id"]
        if path==["auth","logout"] and method=="POST":
            with self.db.connect() as q:
                q("DELETE FROM sessions WHERE token=?",(digest(token),))
            return {"ok":True}
        if path==["users","me"]:
            if method=="GET":
                return user
            with self.db.connect() as q:
                if method=="PATCH":
                    updated_name=name(body.get("name",user["name"]))
                    profile=body.get("profile",user["profile"])
                    check(profile in PROFILES,"Невідомий профіль.")
                    q("UPDATE users SET name=?, profile=? WHERE id=?",(updated_name,profile,owner))
                    return {**user,"name":updated_name,"profile":profile}
                if method=="DELETE":
                    current=q("SELECT password FROM users WHERE id=?",(owner,)).fetchone()["password"]
                    password=body.get("password")
                    check(isinstance(password,str) and len(password)<=128 and
                          hmac.compare_digest(password_hash(password,current.split("$",1)[0]),current),
                          "Підтвердьте видалення поточним паролем.",403)
                    q("DELETE FROM users WHERE id=?",(owner,))
                    return {"ok":True}
        if len(path)==2 and path[0]=="geocode" and path[1] in ("search","reverse") and method=="GET":
            self.throttle((owner,"geo"),15)
            return self.geocode(path[1],args)
        if path==["routes","calculate"] and method=="POST":
            self.throttle((owner,"route"),12)
            return self.route_calculation(body,owner)
        if path==["analytics"] and method=="GET":
            return self.analytics(owner,args)
        if path[0]=="admin":
            check(user["role"]=="admin","Потрібна роль адміністратора.",403)
            return self.admin(method,path,owner,body)
        kind={"routes":"route","history":"history","templates":"template"}.get(path[0])
        if kind:
            return self.manage(method,path,args,body,owner,kind)
        raise Error(404,"Сторінку не знайдено.")

    def manage(self,method,path,args,body,owner,kind):
        with self.db.connect() as q:
            if len(path)==1:
                if method=="GET":
                    return self.records(q,owner,kind,args)
                if method=="POST" and kind in ("route","template"):
                    title=name(body.get("title"))
                    if kind=="route":
                        item=self.item(q,owner,"history",body.get("calculation_id",""))
                        record=item["payload"]
                        chosen=body.get("selected",0)
                        check(type(chosen) is int and 0<=chosen<len(record["variants"]),"Невідома альтернатива.")
                        record["selected"]=chosen
                        return self.insert(q,owner,kind,title,item["profile"],record)
                    weights=body.get("weights")
                    check(isinstance(weights,list),"Передайте вагові коефіцієнти.")
                    normalize(weights)
                    profile=body.get("profile","custom")
                    check(profile in PROFILES or profile=="custom","Невідомий профіль.")
                    return self.insert(q,owner,kind,title,profile,
                                       {"points":points_from(body.get("points")),"weights":weights,"profile":profile})
            if len(path)>=2:
                item=self.item(q,owner,kind,path[1])
                if len(path)==3 and kind in ("route","history") and method=="GET" and path[2]=="export":
                    selected=args.get("selected")
                    if selected is not None:
                        index=int(selected)
                        check(0<=index<len(item["payload"]["variants"]),"Невідома альтернатива.")
                        item["payload"]["selected"]=index
                    return download(item,args.get("format","json"))
                if path[2:]==["duplicate"] and method=="POST" and kind in ("route","template"):
                    return self.insert(q,owner,kind,(item["title"]+" (копія)")[:100],item["profile"],item["payload"])
                if len(path)==2:
                    if method=="GET":
                        return item
                    if method=="PATCH" and kind in ("route","template"):
                        q("UPDATE items SET title=? WHERE id=? AND owner=?",(name(body.get("title")),item["id"],owner))
                        return self.item(q,owner,kind,item["id"])
                    if method=="DELETE" and kind in ("route","template"):
                        q("DELETE FROM items WHERE id=? AND owner=?",(item["id"],owner))
                        return {"ok":True}
        raise Error(404,"Дію не знайдено.")

    def analytics(self,owner,args):
        params=[owner]
        where="owner=? AND kind='history'"
        span=int(args.get("days","30"))
        check(span in (7,30,90,365),"Невідомий період.")
        from datetime import timedelta
        params.append((datetime.now(timezone.utc)-timedelta(days=span-1)).strftime("%Y-%m-%d"))
        where+=" AND substr(created,1,10)>=?"
        with self.db.connect() as q:
            rows=q("SELECT profile,created,payload FROM items WHERE "+where+" ORDER BY created",params).fetchall()
        totals={"count":0,"km":0,"minutes":0,"average":0,"by_day":{},"by_profile":{},"alternative_count":0}
        for row in rows:
            variants=json.loads(row["payload"])["variants"]
            totals["count"]+=1
            totals["km"]+=variants[0]["km"]
            totals["minutes"]+=variants[0]["minutes"]
            totals["alternative_count"]+=len(variants)-1
            for key,value in (("by_day",row["created"][:10]),("by_profile",row["profile"])):
                totals[key][value]=totals[key].get(value,0)+1
        if totals["count"]:
            totals["average"]=totals["km"]/totals["count"]
        return totals

    def record_fault(self,kind):
        with self.db.connect() as q:
            q("INSERT INTO audit_logs VALUES(?,?,?)",(str(uuid4()),now(),kind))
            q("""DELETE FROM audit_logs WHERE id IN (
                 SELECT id FROM audit_logs ORDER BY created DESC,id DESC LIMIT 300 OFFSET 300)""")

    def admin(self,method,path,owner,body):
        with self.db.connect() as q:
            if path==["admin","overview"] and method=="GET":
                users=q("SELECT id,name,role,status FROM users ORDER BY id LIMIT 200").fetchall()
                stats=q("SELECT kind, COUNT(*) AS total FROM items GROUP BY kind").fetchall()
                errors=q("SELECT created,event FROM audit_logs ORDER BY created DESC,id DESC LIMIT 25").fetchall()
                return {"users":[dict(u) for u in users],"stats":[dict(s) for s in stats],"events":[dict(e) for e in errors],
                        "routing":bool(os.getenv("VALHALLA_URL") or os.getenv("ROUTING_GRAPH") or os.getenv("HEIGIT_API_KEY")),
                        "geocoding":bool(os.getenv("GEOCODER_URL") or os.getenv("HEIGIT_API_KEY"))}
            if len(path)==3 and path[1]=="users" and method=="PATCH":
                status=body.get("status")
                check(path[2]!=owner and status in ("active","suspended"),"Некоректний статус.")
                q("UPDATE users SET status=? WHERE id=? AND role='user'",(status,path[2]))
                if status=="suspended":
                    q("DELETE FROM sessions WHERE owner=?",(path[2],))
                return {"ok":True}
        raise Error(404,"Дію не знайдено.")
