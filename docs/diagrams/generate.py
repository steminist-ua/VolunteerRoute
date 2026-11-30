"""Create synchronized diagram sources and SVG files from a compact definition."""
from html import escape
from pathlib import Path
import textwrap

HERE=Path(__file__).resolve().parent
DIAGRAMS={
"01-context":("Контекст системи","flow",[
("vol","Волонтер або координатор"),("web","VolunteerRoute"),("osm","OpenStreetMap і геокодер"),("val","Valhalla"),("admin","Адміністратор"),
("mail","Resend")],[("vol","web","планує доставку"),("web","osm","запит адрес"),("web","val","запит дороги"),
("admin","web","керує статусами"),("web","mail","лист відновлення")]),
"02-use-cases":("Варіанти використання","flow",[
("guest","Гість"),("user","Користувач"),("admin","Адміністратор"),("sample","Навчальний сценарій"),
("register","Реєстрація та вхід"),("plan","Планування і порівняння"),("reuse","Збереження та експорт"),
("role","Статуси облікових записів")],[("guest","sample","відкрити"),("guest","register","отримати доступ"),("user","plan","налаштувати"),
("user","reuse","повторно використати"),("admin","role","керувати")]),
"03-components":("Компоненти застосунку","flow",[
("ui","SPA React"),("api","FastAPI / WSGI"),("service","Сервіси застосунку"),
("routing","Модуль маршруту"),("db","Репозиторій SQL"),("geo","Геокодування"),("val","Граф / Valhalla"),("exports","Автентифікація та експорт")],
[("ui","api","REST"),("api","service","оброблення"),("service","routing","розрахунок"),("service","db","запит за власником"),
("service","geo","адреса"),("routing","val","дорожні дані"),("service","exports","сесія та файли")]),
"04-classes":("Класи та залежності","class",[
("Service","Service","dispatch()","route_calculation()","manage()"),("DB","DB","migrate()","connect()"),
("Graph","Graph","snap()","path()","candidates()"),("Edge","Edge","start · end","meters · seconds","surface · signal")],
[("Service","DB","зберігає"),("Service","Graph","подає точки"),("Graph","Edge","містить")]),
"05-login":("Послідовність автентифікації","sequence",[
("user","Користувач"),("ui","SPA"),("api","Сервіс сесій"),("db","SQL")],
[("user","ui","Увести email і пароль"),("ui","api","POST /auth/login"),("api","db","Знайти профіль та хеш"),
("db","api","Профіль"),("api","db","Записати хеш сесії"),("api","ui","Повернути Bearer-токен"),("ui","user","Відкрити планувальник")]),
"06-planning":("Послідовність розрахунку","sequence",[
("ui","Планувальник"),("api","Сервіс"),("route","Граф або Valhalla"),("db","SQL")],
[("ui","api","Передати точки та ваги"),("api","route","Знайти варіанти для кожної пари"),("route","api","Повернути дорожні відрізки"),
("api","db","Записати підсумок в історію"),("api","ui","Геометрія, оцінки, повнота")]),
"07-activity":("Діяльність планування доставки","flow",[
("a","Задати зупинки"),("b","Обрати критерії"),("c","Перевірити параметри"),("d","Виправити дані"),("e","Розрахувати"),
("f","Порівняти на карті"),("g","Зберегти або експортувати")],[("a","b","далі"),("b","c","розрахунок"),("c","d","є помилка"),
("d","a","уточнити"),("c","e","параметри дійсні"),("e","f","результат"),("f","g","вибір")]),
"08-deployment":("Цільове розгортання","flow",[
("browser","Браузер"),("pages","GitHub Pages"),("render","Render · FastAPI"),("val","Сервер Valhalla"),
("pg","PostgreSQL / PostGIS"),("resend","Resend"),("tiles","Картографічний сервер")],
[("browser","pages","HTTPS · assets"),("browser","render","HTTPS · REST"),("browser","tiles","HTTPS · тайли"),
("render","val","приватні або HTTPS-запити"),("render","pg","SQL · TLS"),("render","resend","HTTPS")]),
"09-er":("Модель бази даних","er",[
("USERS","Користувачі","id PK","email UNIQUE","role · status · profile"),("SESSIONS","Сесії","token PK","owner FK","expires"),
("RESETS","Відновлення","token PK","owner FK","expires"),("ITEMS","Записи","id PK","owner FK","kind · created · payload","route_geometry SRID 4326")],
[("USERS","SESSIONS","володіє"),("USERS","RESETS","може отримати"),("USERS","ITEMS","має")]),
"10-algorithm":("Алгоритм багатокритеріального пошуку","flow",[
("a","Нормувати чотири ваги"),("b","Розділити маршрут на пари"),("c","Знайти доступні шляхи"),("d","Оцінити ребра"),
("e","Агрегувати відрізки"),("f","Відсіяти подібні варіанти"),("g","Повернути результат і повноту")],
[("a","b","валідні ваги"),("b","c","для пари"),("c","d","атрибути"),("d","e","накопичення"),("e","f","ранжування"),("f","g","до 4 маршрутів")]),
"11-geo":("Оброблення дорожніх даних","flow",[
("a","Екстракт OpenStreetMap"),("b","Підготовка тайлів"),("c","Valhalla"),("d","Індекс світлофорів"),("e","Регіональний граф XML"),
("f","Оцінювання Python"),("g","GeoJSON WGS84")],[("a","b","PBF"),("b","c","підготовлені дані"),("a","d","відомі вузли"),
("a","e","регіональний XML"),("c","f","геометрія й атрибути"),("d","f","спостереження"),("e","f","зважені ребра"),("f","g","довгота · широта")]),
"12-ci":("Тестування та CI/CD","flow",[
("a","Git push або pull request"),("b","Перевірки Python"),("c","Перевірки React і збірка"),("d","Playwright"),
("e","Артефакти перевірки"),("f","GitHub Pages"),("g","Перевірка публічної версії")],
[("a","b","CI"),("b","c","залежності й типи"),("c","d","браузерні сценарії"),("d","e","скриншоти та трасування"),
("d","f","після успіху"),("f","g","HTTPS")]),
}

def mermaid(title,kind,nodes,edges):
    if kind=="sequence":
        return "sequenceDiagram\n"+"".join(f"  participant {k} as {n}\n" for k,n in nodes)+"".join(f"  {a}->>{b}: {label}\n" for a,b,label in edges)
    if kind=="class":
        return "classDiagram\n"+"".join(f"  class {k} {{\n"+"".join(f"    +{field}\n" for field in fields)+"  }\n" for k,_,*fields in nodes)+"".join(f"  {a} --> {b} : {l}\n" for a,b,l in edges)
    if kind=="er":
        return "erDiagram\n"+"".join(f'  {a} ||--o{{ {b} : "{l}"\n' for a,b,l in edges)+"""  USERS {
    text id PK
    text email UK
    text role
  }
  SESSIONS {
    text token PK
    text owner FK
    bigint expires
  }
  RESETS {
    text token PK
    text owner FK
    bigint expires
  }
  ITEMS {
    text id PK
    text owner FK
    text payload
    geometry route_geometry
  }
"""
    return "flowchart TD\n"+"".join(f'  {k}["{n}"]\n' for k,n in nodes)+"".join(f'  {a} -->|"{l}"| {b}\n' for a,b,l in edges)

def txt(x,y,value,size=17,weight=500,anchor="middle"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="#19352b" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}">{escape(value)}</text>'

def node(x,y,width,height,label,fields):
    head=textwrap.wrap(label,width=27)
    result=[f'<rect x="{x-width/2}" y="{y}" width="{width}" height="{height}" rx="13" fill="#edf5ee" stroke="#afc8b8" />']
    result.extend(txt(x,y+28+j*19,t,15,700) for j,t in enumerate(head))
    result.extend(txt(x,y+55+len(head[1:])*19+j*15,t,12) for j,t in enumerate(fields))
    return "".join(result)

def svg(title,kind,nodes,edges):
    width=980
    if kind=="sequence":
        height=175+len(edges)*54
        xs={n[0]:130+i*((width-260)/(len(nodes)-1)) for i,n in enumerate(nodes)}
        lines=[node(xs[k],70,180,45,label,[]) for k,label in nodes]
        for x in xs.values():
            lines.append(f'<path d="M{x} 115V{height-22}" stroke="#aac2b1" stroke-dasharray="5 5"/>')
        for i,(a,b,label) in enumerate(edges):
            y=140+i*54
            lines.extend([txt((xs[a]+xs[b])/2,y,label,13),f'<path d="M{xs[a]} {y+10}H{xs[b]}" stroke="#327057" marker-end="url(#arrow)"/>'])
    else:
        height=110+len(nodes)*75
        positions={k:(230 if i%2==0 else 750,65+i*74) for i,(k,*_) in enumerate(nodes)}
        lines=[]
        for i,(a,b,label) in enumerate(edges):
            x1,y1=positions[a];x2,y2=positions[b]
            cut=300+(i%5)*52
            start=x1+(116 if x1<490 else -116);end=x2+(116 if x2<490 else -116)
            y1+=22;y2+=35
            lines.append(f'<path d="M{start} {y1}H{cut}V{y2}H{end}" stroke="#4b8b70" stroke-width="1.5" fill="none" marker-end="url(#arrow)"/>')
        for k,label,*fields in nodes:
            x,y=positions[k]; lines.append(node(x,y,232,59+16*len(fields),label,fields))
        if kind in ("class","er"):
            height+=76
        height+=38
        lines.append(txt(35,height-24," · ".join(f"{a} → {b}  {label}" for a,b,label in edges[:3]),12,500,"start"))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">
<defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0 0L7 3.5L0 7z" fill="#327057"/></marker></defs>
<rect width="100%" height="100%" rx="17" fill="#fcfdfb"/>
{txt(35,37,title,22,700,"start")}
{"".join(lines)}
</svg>'''

rows=["# Діаграми VolunteerRoute","","| Діаграма | Джерело | Експорт |","|---|---|---|"]
for key,(title,kind,nodes,edges) in DIAGRAMS.items():
    (HERE/(key+".mmd")).write_text(mermaid(title,kind,nodes,edges))
    (HERE/(key+".svg")).write_text(svg(title,kind,nodes,edges))
    rows.append(f"| {title} | [Mermaid]({key}.mmd) | [SVG]({key}.svg) |")
(HERE/"README.md").write_text("\n".join(rows)+"\n")
