# RELEASE.MD

## 0.1.2 — Docker + Python 3.13

### Changes

- Python поднят до **3.13** (`pyproject.toml` / `poetry.lock`)
- Docker: `Dockerfile` (API), `frontend/Dockerfile` (UI + nginx), `docker-compose.yml`
- `DATABASE_URL` и `CORS_ORIGINS` через env; SQLite volume `api-data` в Compose
- UI: `VITE_API_BASE` для адреса API при сборке

### Impact for QA

- Подъём стенда: `docker compose up --build` → UI `:5173`, API `:8080`
- Локальный Poetry-путь требует Python **3.13+**
- Данные API в Docker переживают перезапуск контейнера (volume); `docker compose down -v` сбрасывает БД и seed заново
- Порты и сценарии UI/API без изменений относительно 0.1.1

## 0.1.1 — API freeze docs + UI v0.1 catalog

### Changes

- `DOCS.MD`: полная заморозка API на русском — response-схемы, статусы (`ACTIVE`, `SUBMITTED`), коды ошибок 400/404/409, отличие 422, коды `decision_reasons`
- UI v0.1 (`frontend/`): светлая витрина, 2 продукта, логотипы топ-7 банков, форма заявки → экран «ожидайте»
- CORS на API для `http://localhost:5173`
- Из UI: создание client + application `DRAFT` без `submit`

### Impact for QA

- Документация API — источник истины для контрактного тестирования и негативных кодов
- UI happy path: выбрать продукт → заполнить форму → увидеть «Приняли вашу заявку, ожидайте»; в БД/API заявка остаётся `DRAFT`
- Вкладки UI и ЛК недоступны — не заводить дефекты на клик по ним
- Полный API-путь (submit → contract → payment) по-прежнему через OpenAPI/`DOCS.MD` / pytest, не через UI

## 0.1.0 — Initial credit & loan practice stand

### Changes

- Modular monolith (Handler → Service → Repo): `product`, `client`, `application`, `underwriting`, `contract`, `schedule`, `payment`
- Seeded products: consumer credit and micro loan with catalog limits from product requirements
- Application submit: random rate before scoring, Rule Engine, auto contract + annuity schedule on approve
- Payments against schedule; contract closes when fully paid
- API on port **8080**; docs in `DOCS.MD`
- Dependency management via **Poetry** (`pyproject.toml` / `poetry.lock`)

### Impact for QA

- Happy path: create client → create application → submit → inspect contract/schedule → pay installments → contract `CLOSED`
- Negative cases for Rule Engine: age &lt;20/&gt;70, load &gt;65%, free income &lt;25% with future payment, loan income &lt;20000
- Boundary amounts/terms per product catalog
- Money precision: all amounts 2 dp; last schedule row absorbs residual
- Rate is assigned once on submit and must match contract/schedule
- Rejected applications must not have a contract (`GET .../contract` → 404)
- Partial payments leave installment `PARTIALLY_PAID`; overpay returns `payment_exceeds_due`
