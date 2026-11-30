# REST API VolunteerRoute

Базовий шлях приватних і демо-методів — `/api/v1`. Окремий маршрут `GET /health` перевіряє з’єднання з БД і відображає наявність параметрів інтеграції. Інтерактивна специфікація FastAPI генерується на `/docs`, а JSON OpenAPI на `/openapi.json`.

У приватних запитах використовується заголовок `Authorization: Bearer <token>`. Токен видають `POST /api/v1/auth/login` і `POST /api/v1/auth/register`. Сесія чинна до 24 годин і відкликається через `POST /api/v1/auth/logout`.

| Метод і шлях від `/api/v1` | Вхід і результат |
|---|---|
| POST /auth/register | `email, name, password` → `user, token` |
| POST /auth/login | `email, password` → `user, token` |
| POST /auth/recover | `email` → підтвердження, якщо налаштовано доставлення листа |
| POST /auth/reset | `token, password` → підтвердження |
| GET, PATCH, DELETE /users/me | Профіль, оновлення `name, profile`, видалення з `password` |
| GET /geocode/search | `q` → масив координат, назв і адрес |
| GET /geocode/reverse | `lat, lon` → адресні дані |
| GET /profiles | Назви й ваги пресетів |
| POST /routes/calculate | `points, weights, profile` → варіанти й ID історії |
| POST /demo/calculate | Ті самі параметри → розрахунок навчального графа |
| GET, POST /routes | Список або збереження з `title, calculation_id, selected` |
| GET, PATCH, DELETE /routes/{id} | Перегляд, перейменування, видалення |
| POST /routes/{id}/duplicate | Дублювання |
| GET /routes/{id}/export | `format=csv\|json\|geojson`, необов’язково `selected` |
| GET /history, /history/{id} | Список або знімок розрахунку |
| GET /history/{id}/export | Експорт розрахунку |
| GET, POST /templates | Список або збереження `title, points, weights, profile` |
| GET, PATCH, DELETE /templates/{id} | Перегляд, перейменування, видалення |
| POST /templates/{id}/duplicate | Дублювання |
| GET /analytics | `days=7\|30\|90\|365` |
| GET /admin/overview | Технічні дані й категорії помилок для ролі адміністратора |
| PATCH /admin/users/{id} | Статус `active\|suspended` |

Колекції підтримують `q, sort, profile, from, to, offset`. Сервер повертає до 20 записів за запит. Для розрахунку потрібні 2–12 точок з `lat, lon, name` і необов’язковими `address, note`, масив чотирьох ваг та ключ профілю. Геометрія форматів GeoJSON має порядок `[довгота, широта]` WGS84.

Типові помилки повертають JSON з `detail`. Код 401 означає відсутню або недійсну сесію, 403 — відсутність ролі чи дозволу, 404 — відсутній або недоступний запис, 422 — невалідні дані чи відсутність шляху, 429 — ліміт, 503 — недоступний зовнішній сервіс.
