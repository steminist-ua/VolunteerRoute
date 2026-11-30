# Тест-план і звіт

Дата перевірки — 29.11.2026. Локально використано Python 3.11, SQLite, Node.js 22 і Vite. Дані експериментів містять лише навчальний граф і тестові облікові записи.

| Набір | Результат |
|---|---|
| Python unittest, ядро, імпорт, власники, API і розширення | 15 пройдено. 2 інтеграції пропущено через відсутність залежностей FastAPI і цільової бази. |
| Node.js test, навчальний рушій | 3 пройдено |
| TypeScript і Vite, звичайна та автономна збірки | Пройдено |
| Локальне трасування рядків Python | `trace` зафіксував 240/263 рядків ядра (91%). Окрему перевірку pytest-cov у CI підготовлено. |
| Встановлення залежностей frontend за lockfile | Пройдено з доступного кешу на macOS ARM64 |
| Відновлення пошти та Nominatim | Перевірено внутрішню логіку зі стабами. Зовнішні інтеграції залишаються для приймання. |
| Playwright і 12 скриншотів | Сценарії підготовлено. Локальна мережа блокує прослуховування порту, а запуск локального браузера завершився до завантаження сторінки. |
| FastAPI, PostgreSQL/PostGIS, аналіз залежностей, вимоги покриття | Налаштовано в CI. Зовнішній запуск потребує репозиторію. |
| Географічні маршрути, браузерна сумісність та WCAG-аудит | Підлягають виконанню на цільовій інфраструктурі. |

## Матриця трасування

| Вимоги | Компонент | Тест чи сценарій | Стан |
|---|---|---|---|
| FR-01, FR-15 | service.auth, sessions, users | test_register_login_logout_profile_and_delete, test_address_lookup_and_account_recovery_with_stub | Пройдено локально |
| FR-02, FR-03 | map.tsx, points_from, geocode | test_guest_validation_cors_and_disabled_provider, UI register plan save | Валідацію перевірено. Браузер і реальний геокодер очікують |
| FR-04–FR-07 | Graph, normalize, calculate | test_normalization, test_profiles_change_shortest_graph_path, test_segments_and_alternatives | Пройдено |
| FR-08, FR-09 | Valhalla, summarize, planner | test_valhalla_candidate_generation, test_signal_dedup_unknown_surface_and_discontinuity | Перевірено контрольні дані й адаптер зі стабом |
| FR-10–FR-14 | items, analytics, download | test_route_history_export_crud_and_isolation, UI register plan save | Пройдено API. Браузер очікує |
| Адміністрування | role, status, audit_logs | test_admin_status_and_sanitized_error_events | Пройдено |
| NFR-01, NFR-02, NFR-11, NFR-12 | SPA | Playwright при 360–1920 px, обидві теми, контроль розміру та помилок | Підготовлено, очікує запуску |
| NFR-03, NFR-06 | деплой, FastAPI | HTTPS smoke, test_openapi_and_fastapi_permissions | Очікує |
| NFR-04, NFR-13 | авторизація, ліміти, SQL | сценарій із другим власником і гостьові запити | Частково перевірено локально |
| NFR-05, NFR-07–NFR-10, NFR-14 | backend, конфігурація | build, lockfile, import, провайдери | Локальну частину перевірено |

## Приймальні маршрути

Використати публічні установи, вокзали або музеї як старт, фініш і проміжну точку. Перевірити Кам’янське, Дніпро, Київ, Львів, Кам’янське → Дніпро та Київ → Львів. Для кожного зафіксувати джерело і дату даних, ваги, відстань, ETA, відомі світлофори, покриття, кількість варіантів і час відповіді. Повторити з помилкою сервісу та з неповними даними.
