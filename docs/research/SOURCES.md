# Джерела та огляд програмних аналогів

Дата звернення до онлайн-документації — 29.11.2026.

| Рішення | Зупинки | Налаштування та дані | Розгортання |
|---|---|---|---|
| Google Maps Routes API | Міжточки `intermediates`, до 25 у Compute Routes | Профілі руху й умови маршруту на платформі Google Maps. Є правила тарифікації та обмеження використання. | Керований API Google |
| OSRM | Route для заданого порядку, Trip для обхідного маршруту | Джерело OSM, профілі Lua зазвичай застосовуються під час підготовки графа. HTTP API надає геометрію, відстань, час та альтернативи за наявності. | Самостійне розгортання з підготовленими даними |
| GraphHopper | Кілька точок та профілі маршрутизації | Custom Model дає можливість керувати пріоритетами та швидкістю за закодованими дорожніми атрибутами. Перевіряйте умови окремо для комерційного API й власного рушія. | Керований API або власний Java-рушій |
| Valhalla | Зупинки з координатами, маршрути й відрізки | Динамічні налаштування, альтернативи та map matching. Підготовлені тайли OSM; підтримку конкретних trace attributes звіряти з версією рушія. | Власний сервіс із підготовленими тайлами |

Valhalla обрано як кандидат на масштабування реальної маршрутизації, з окремим контролем прикладної функції оцінювання. Національний екстракт України займає сотні МБ у стисненому вигляді. Точне використання RAM, диску та час підготовки залежатимуть від версії, параметрів імпорту та інфраструктури.

## Нормативні та алгоритмічні джерела

- Dijkstra, E. W. (1959). *A note on two problems in connexion with graphs*. Numerische Mathematik, 1, 269–271. DOI [10.1007/BF01386390](https://doi.org/10.1007/BF01386390).
- Yen, J. Y. (1971). *Finding the K Shortest Loopless Paths in a Network*. Management Science, 17(11), 712–716. DOI [10.1287/mnsc.17.11.712](https://doi.org/10.1287/mnsc.17.11.712). Розглянуто як альтернативний метод для майбутнього повнішого пошуку.
- Butler, H., Daly, M., Doyle, A., Gillies, S., Hagen, S., Schaub, T. (2016). *The GeoJSON Format*. IETF RFC 7946. [RFC 7946](https://www.rfc-editor.org/rfc/rfc7946).
- W3C (2023). *Web Content Accessibility Guidelines (WCAG) 2.2*. [WCAG 2.2](https://www.w3.org/TR/WCAG22/).

## Офіційна документація

- Google. *Set intermediate waypoints*. [Routes API](https://developers.google.com/maps/documentation/routes/intermed_waypoints).
- Project OSRM. *HTTP API*. [Документація OSRM](https://project-osrm.org/docs/v5.24.0/api/).
- GraphHopper. *OpenAPI and Custom Model*. [Документація GraphHopper](https://docs.graphhopper.com/).
- Valhalla. *Route API reference and OpenAPI*. [API маршрутизації](https://valhalla.github.io/valhalla/api/route/api-reference/) · [OpenAPI](https://github.com/valhalla/valhalla/blob/master/docs/docs/api/openapi.yaml).
- Geofabrik. *OpenStreetMap Ukraine extract*. [Ukraine](https://download.geofabrik.de/europe/ukraine/).
- OpenStreetMap Foundation. *Nominatim usage policy, tile usage policy, copyright*. [Nominatim](https://operations.osmfoundation.org/policies/nominatim/) · [Тайли](https://operations.osmfoundation.org/policies/tiles/) · [Ліцензія та атрибуція](https://www.openstreetmap.org/copyright).
- Cloudflare. *Pages platform limits and serving*. [Обмеження](https://developers.cloudflare.com/pages/platform/limits/) · [Обслуговування сторінок](https://developers.cloudflare.com/pages/configuration/serving-pages/).
- GitHub. *GitHub Pages limits*. [Обмеження сервісу](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits).
- Render. *Deploy for Free and Pricing*. [Безкоштовне розгортання](https://render.com/docs/free) · [Тарифи](https://render.com/pricing).
- Supabase. *PostGIS extension*. [PostGIS](https://supabase.com/docs/guides/database/extensions/postgis).
