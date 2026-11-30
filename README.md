# VolunteerRoute

VolunteerRoute — українськомовний вебзастосунок для планування автомобільних маршрутів волонтерської доставки. Користувач задає порядок зупинок і ваги відстані, часу, покриття та відомих світлофорів. Застосунок порівнює доступні варіанти й зберігає результати в особистому кабінеті.

**Стан** · Локальна версія й інтерактивна HTML-демонстрація. Публічна інфраструктура ще не розгорнута. Див. [фінальний звіт](docs/FINAL_REPORT.md).

## Запуск із готового ZIP

Відкрийте `VolunteerRoute-demo.html` для навчального планувальника й аналітики без сервера. Готова production-збірка входить до ZIP. Після розпакування на Windows запустіть `START_WINDOWS.cmd` з установленим Python 3.11+ і відкрийте [http://127.0.0.1:8000](http://127.0.0.1:8000). Збірка у ZIP не потребує Node.js для запуску.

## Збірка з вихідного коду

Потрібні Node.js 22 і Python 3.11 або новіший. Локальний HTTP-сервер використовує лише стандартну бібліотеку Python та SQLite.

```bash
cd frontend
npm ci
npm run build
cd ..
PYTHONPATH=backend python3 -m app.http
```

У PowerShell замініть останню команду на дві.

```powershell
$env:PYTHONPATH = "backend"
python -m app.http
```

Відкрийте [головну сторінку](http://127.0.0.1:8000/) або [навчальний планувальник](http://127.0.0.1:8000/#/demo). Гість може обрати міський або міжміський сценарій, змінити профіль і відкрити аналітику навчальних розрахунків. Для використання приватного кабінету зареєструйте локальний обліковий запис. Для розрахунку реальних доріг підключіть Valhalla або імпортуйте перевірений регіональний екстракт.

## FastAPI та PostgreSQL/PostGIS

```bash
docker compose up --build
cd frontend
npm ci
npm run dev
```

OpenAPI буде доступний за [локальною URL-адресою](http://127.0.0.1:8000/docs). Для публікації буде потрібен зовнішній рушій з дорожніми даними України, керований PostgreSQL/PostGIS та HTTPS URL застосунку. Налаштування і smoke-тести описані в [інструкції розгортання](deploy/README.md).

## Перевірки

```bash
PYTHONPATH=backend:backend/tests:. python3 -m unittest discover -s backend/tests -v
cd frontend
npm test
npm run build
npx playwright install chromium
CAPTURE_SCREENSHOTS=1 npm run test:e2e
```

Для Playwright потрібен доступ до localhost, браузер та дозволений запуск процесів. Скриншоти формуються з реального інтерфейсу після перевірок. Для FastAPI/PostGIS у CI потрібні пакети з `backend/requirements.txt`, HTTPX і `VR_POSTGRES_TEST_DSN`.

## Документація

- [REST API](docs/API.md)
- [Специфікація та критерії](docs/requirements/SRS.md)
- [Архітектура, модель даних і рішення](docs/architecture/ARCHITECTURE.md)
- [Алгоритм і модель повноти](docs/architecture/ALGORITHM.md)
- [Діаграми](docs/diagrams/README.md)
- [Інструкція користувача](docs/USER_GUIDE.md)
- [Тести та матриця вимог](docs/testing/TEST_REPORT.md)
- [Дослідження та джерела](docs/research/SOURCES.md)
- [Навчальні експерименти](docs/research/EXPERIMENTS.md)
- [Використання ШІ](docs/AI_USAGE.md)
- [Прогрес](PROGRESS.md)
