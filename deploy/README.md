# Розгортання VolunteerRoute

## Підготовка даних

Для всієї України готуйте граф Valhalla офлайн зі звіреного екстракту Geofabrik. Зберігайте порівнювані результати разом із датою екстракту, версією рушія та checksum. На сервері маршрутизації використовуйте підготовлені тайли й документовані обмеження запитів. Увімкніть доступ до маршрутів і trace attributes. Приклад UX під час розрахунку враховує помилки рушія й неповні атрибути.

Опційно побудуйте індекс відомих світлофорів, щоб отримувати дані незалежно від версії атрибутів Valhalla. Для SQLite-індексу потрібен доступ до файлу з боку FastAPI.

```bash
osmium tags-filter ukraine-latest.osm.pbf n/highway=traffic_signals -o signals.osm
python3 data/scripts/import_signals.py signals.osm data/signals.sqlite3
export SIGNAL_INDEX=data/signals.sqlite3
```

Для регіонального прототипу можна імпортувати невеликий OSM XML з перевіреної області. Регіональний імпортер опрацьовує типи доріг, напрямки, поверхню, прості обмеження доступу та відомі світлофори. Умовні й реляційні обмеження поворотів потребують повноцінного рушія Valhalla.

```bash
python3 data/scripts/import_osm.py local.osm local-roads.json
ROUTING_GRAPH=local-roads.json PYTHONPATH=backend python3 -m app.http
```

## Сервер і дані

1. Створіть PostgreSQL з доступним PostGIS. Користувач розгортання повинен мати право створити розширення й таблиці. Для Supabase використайте рекомендований режим підключення для постійного серверного процесу.
2. Створіть Render Web Service з нового репозиторію та Dockerfile `backend/Dockerfile`. Якщо імпортуєте Blueprint, задайте значення приватних змінних у вебінтерфейсі Render. Free підходить для перевірки API. Він має обмеження пам’яті й може переходити в режим очікування. Для графа національного масштабу потрібен окремий маршрутизаційний процес.
3. Задайте `DATABASE_URL`, `VALHALLA_URL`, `CORS_ORIGINS` і `PUBLIC_WEB_URL`. Для адрес задайте `GEOCODER_URL` і `GEOCODER_AGENT`. Дозвіл постачальника має охоплювати оброблення потрібних адресних запитів. Уникайте публічних сервісів для конфіденційних адрес.
4. Для відновлення пароля налаштуйте перевірений домен відправника Resend і додайте `RESEND_API_KEY` та `MAIL_FROM`. Пробний запит виконайте з тестовою адресою.
5. Якщо налаштовуєте `SIGNAL_INDEX`, розмістіть згенерований індекс у read-only томі або в приватному образі. Оновлюйте його разом з тайлами Valhalla. Для графа та індексу проведіть вимірювання часу, RAM і диску на обраному сервері.

## Frontend

Обрано GitHub Pages як стандартний шлях публікації. <code>#/</code>-маршрути дозволяють відкривати збережені посилання на вкладені екрани без серверних переписувань URL.

1. Створіть новий репозиторій GitHub для VolunteerRoute й завантажте код у `main`.
2. У Settings → Pages оберіть GitHub Actions. У змінних репозиторію задайте `PAGES_ENABLED=true` і `VITE_API_URL` із фактичним HTTPS URL API.
3. Перевірте збірку й тести в Actions. У разі Cloudflare Pages без GitHub Pages використайте Build command `npm ci && npm run build`, Root directory `frontend`, Output directory `dist`, змінну `VITE_API_URL` і Node.js 22.
4. Скопіюйте точний HTTPS origin фронтенду у `CORS_ORIGINS` та повний URL з підшляхом, якщо є, у `PUBLIC_WEB_URL`.

## Приймальний smoke-тест

- Відкрийте HTTPS URL. Відкрийте `/health` і `/docs` API та перевірте, що показано правильний сервер.
- Створіть тестовий профіль, знайдіть публічну цивільну адресу та побудуйте маршрути в Кам’янському, Дніпрі, Львові, Києві й між регіонами.
- Укажіть проміжну точку та змініть ваги. Перевірте відрізки, застереження про покриття, збереження, історію, аналітику та експорт GeoJSON.
- Перевірте ізоляцію між двома власними тестовими профілями й працездатність відновлення пароля. Для оператора виконайте `PYTHONPATH=backend python3 deploy/promote_admin.py address@example.org`.
- Зніміть фактичні метрики й скриншоти. Збережіть час, джерело, версію і конкретні URL до звіту.

## Витрати

Платних ресурсів не створювали. Вартість публічного сервера та доступної RAM Valhalla ще не визначена. Сторінки обмежень містять фактичні умови для вибору інфраструктури. [Render Free](https://render.com/docs/free) · [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) · [Cloudflare Pages](https://developers.cloudflare.com/pages/platform/limits/) · [Supabase PostGIS](https://supabase.com/docs/guides/database/extensions/postgis)

## Безкоштовна конфігурація

Frontend публікується через GitHub Pages. Для API обирається Render Free, для PostgreSQL і PostGIS — Supabase Free. Додайте в Render `DATABASE_URL` з TLS, `CORS_ORIGINS` без підшляху, `PUBLIC_WEB_URL` і `HEIGIT_API_KEY`. HeiGIT забезпечує автомобільні маршрути та Pelias для пошуку адрес. Режим із власним Valhalla зберігається. Поштові секрети додаються окремо, якщо потрібне відновлення пароля.

Запустіть workflow «Prepare Ukraine traffic signals» для підготовки індексу. Поки індекс відсутній, світлофори позначаються як невідомі.
