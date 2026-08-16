# FinTech QA Practice — API / runbook

## Как запустить

### Локально (Poetry, Python 3.13+)

```bash
poetry install
poetry run uvicorn src.main:app --host 0.0.0.0 --port 8080 --reload
```

Тесты:

```bash
poetry run pytest
```

### Docker Compose (API + UI)

```bash
docker compose up --build
```

| Сервис | URL |
|--------|-----|
| API | `http://localhost:8080` |
| UI | `http://localhost:5173` |
| OpenAPI | `http://localhost:8080/docs` |

SQLite в Docker хранится в volume `api-data` (`DATABASE_URL=sqlite:////data/fintech_practice.db`).  
CORS: переменная `CORS_ORIGINS` (по умолчанию `localhost:5173`, `localhost:80`, `localhost`).

Остановка:

```bash
docker compose down
```

### Параметры стенда

| Параметр | Значение |
|----------|----------|
| Python | **3.13+** |
| Base URL | `http://localhost:8080` |
| OpenAPI | `http://localhost:8080/docs` |
| Health | `GET /health` → `{ "status": "ok" }` |
| SQLite (локально) | `fintech_practice.db` (создаётся при старте) |
| Seed-продукты | коды `CONSUMER_CREDIT`, `MICRO_LOAN` (UUID генерируются при seed) |

## Каталог продуктов

### CONSUMER_CREDIT (CREDIT)

| Поле | Значение |
|------|----------|
| Сумма | 10 000 … 2 000 000 RUB |
| Срок | 6 … 60 месяцев |
| Годовая ставка | 20–28% (случайная при submit) |

### MICRO_LOAN (LOAN)

| Поле | Значение |
|------|----------|
| Сумма | 2 000 … 100 000 RUB |
| Срок | 7 … 60 дней (макс. 2 месяца) |
| Годовая ставка | 275–365% (случайная при submit) |

График: аннуитет. Деньги: `Decimal`, `ROUND_HALF_UP` до 2 знаков; остаток — на последнем платеже.

## Статусы домена

| Сущность | Значения | Примечание |
|----------|----------|------------|
| Заявка | `DRAFT` → (`SUBMITTED`) → `APPROVED` \| `REJECTED` | Создание = `DRAFT`. Submit только из `DRAFT`. `SUBMITTED` выставляется внутри submit и сразу сменяется на итог |
| Контракт | `ACTIVE`, `CLOSED` | При одобрении — `ACTIVE`; после полной оплаты — `CLOSED` |
| Платёж графика | `PENDING`, `PARTIALLY_PAID`, `PAID` | |

## Движок правил (на `POST /applications/{id}/submit`)

Порядок:

1. Назначить случайный `annual_rate` в диапазоне продукта
2. Посчитать аннуитетный платёж `P`; `future_monthly = P` (CREDIT) или `P * 30` (LOAN)
3. Проверить правила

Общие правила:

| Правило | Отказ, если | Код в `decision_reasons` |
|---------|-------------|--------------------------|
| Возраст | `age < 20` или `age > 70` | `age_out_of_range` |
| Доход | `income <= 0` | `income_not_positive` |
| Текущая нагрузка | `current_load / income > 0.65` | `current_load_exceeds_65_percent` |
| Свободный доход 25% | `(current_load + future_monthly) / income > 0.75` | `free_income_below_25_percent` |

Только для LOAN:

| Правило | Отказ, если | Код |
|---------|-------------|-----|
| Минимальный доход | `income < 20000` | `loan_income_below_20000` |

`credit_rating` хранится, в решениях v1 не используется.

При `APPROVED`: контракт и график создаются автоматически. Ставка повторно не роллится.

## Спецификация API

### Продукты

#### `GET /products` → 200

Массив продуктов. Поля элемента:

`id`, `code`, `name`, `product_type` (`CREDIT` \| `LOAN`), `min_amount`, `max_amount`, `min_term`, `max_term`, `term_unit` (`MONTH` \| `DAY`), `min_annual_rate`, `max_annual_rate`

#### `GET /products/{product_id}` → 200

Один продукт (те же поля).

| HTTP | code |
|------|------|
| 404 | `product_not_found` |

### Клиенты

#### `POST /clients` → **201**

Тело:

```json
{
  "full_name": "Ivan Ivanov",
  "age": 35,
  "income": "100000.00",
  "current_load": "10000.00",
  "credit_rating": 700
}
```

Ограничения: `full_name` 1–256; `age` 0–150; `income` ≥ 0; `current_load` ≥ 0; `credit_rating` 0–1000.

Ответ `ClientOut`: `id`, `full_name`, `age`, `income`, `current_load`, `credit_rating`

#### `GET /clients/{client_id}` → 200

| HTTP | code |
|------|------|
| 404 | `client_not_found` |

### Заявки

#### `POST /applications` → **201**

```json
{
  "client_id": "<uuid>",
  "product_id": "<uuid>",
  "amount": "100000.00",
  "term": 12
}
```

`amount` > 0, `term` > 0; дополнительно — в диапазоне продукта.

Ответ `ApplicationOut`: `id`, `client_id`, `product_id`, `amount`, `term`, `status` (`DRAFT`), `annual_rate` (`null`), `future_monthly` (`null`), `decision_reasons` (`[]`)

| HTTP | code |
|------|------|
| 400 | `amount_out_of_range`, `term_out_of_range` |
| 404 | `client_not_found`, `product_not_found` |

#### `GET /applications/{application_id}` → 200

| HTTP | code |
|------|------|
| 404 | `application_not_found` |

#### `POST /applications/{application_id}/submit` → 200

Тело пустое. Ответ: `ApplicationOut` со статусом `APPROVED` \| `REJECTED`, заполненными `annual_rate`, `future_monthly`, `decision_reasons`.

| HTTP | code |
|------|------|
| 409 | `invalid_application_status` (не `DRAFT`) |
| 404 | `application_not_found` |

#### `GET /applications/{application_id}/contract` → 200

Контракт заявки. При отказе / отсутствии контракта — 404.

| HTTP | code |
|------|------|
| 404 | `contract_not_found` |

### Контракты и график

#### `GET /contracts/{contract_id}` → 200

`ContractOut`: `id`, `application_id`, `client_id`, `product_id`, `amount`, `term`, `term_unit`, `annual_rate`, `status` (`ACTIVE` \| `CLOSED`)

| HTTP | code |
|------|------|
| 404 | `contract_not_found` |

#### `GET /contracts/{contract_id}/schedule` → 200

Массив `ScheduleItemOut`: `id`, `contract_id`, `period_number`, `payment_amount`, `principal_amount`, `interest_amount`, `remaining_balance`, `paid_amount`, `status`

| HTTP | code |
|------|------|
| 404 | `schedule_not_found` (пустой график / нет контракта) |

### Платежи

#### `POST /contracts/{contract_id}/payments` → **201**

```json
{ "amount": "1000.00" }
```

Списывается на ближайший непогашенный платёж. Сумма `> 0` и `<=` остатку к оплате по этому платежу.  
Когда все платежи `PAID`, статус контракта → `CLOSED`.

Ответ `PaymentOut`: `id`, `contract_id`, `schedule_item_id`, `amount`, `contract_status`, `installment_status`

| HTTP | code |
|------|------|
| 400 | `invalid_payment_amount`, `payment_exceeds_due` |
| 404 | `contract_not_found` |
| 409 | `contract_not_active`, `no_open_installments` |

## Формат ошибок

Ошибки приложения (`AppError`):

```json
{ "error": { "code": "validation_error", "message": "..." } }
```

| HTTP | Типичные code |
|------|----------------|
| 400 | `validation_error`, `amount_out_of_range`, `term_out_of_range`, `invalid_payment_amount`, `payment_exceeds_due` |
| 404 | `not_found`, `product_not_found`, `client_not_found`, `application_not_found`, `contract_not_found`, `schedule_not_found`, `schedule_item_not_found` |
| 409 | `conflict`, `invalid_application_status`, `contract_not_active`, `no_open_installments`, `contract_exists`, `missing_rate` |

**422** (валидация Pydantic/FastAPI) — **другой** формат тела (стандарт FastAPI), не envelope `{error:{…}}`.

## UI

- Frontend: React + Vite
- Локально: порт **5173** (`npm run dev`)
- Docker: тот же порт **5173** → nginx внутри контейнера на 80
- Запуск локально:

```bash
cd frontend
npm install
npm run dev
```

- URL: `http://localhost:5173`
- API base: `http://localhost:8080` (переменная сборки `VITE_API_BASE`; CORS через `CORS_ORIGINS`)

### Что доступно в v0.1

- Главный экран: каталог 2 продуктов (`GET /products`)
- Полоса партнёров (топ-7 банков: Сбер, ВТБ, Газпромбанк, Альфа-Банк, Т-Банк, Россельхозбанк, Совкомбанк)
- Оформление заявки: форма → `POST /clients` + `POST /applications` (`DRAFT`) → экран «Приняли вашу заявку, ожидайте»
- Submit заявки из UI **не вызывается**

### Что недоступно

- Вкладки навигации (Кредиты, Займы, Ипотека, Автокредит, Обращения, Документы, ЛК) — disabled
- Роутинг по разделам
- Личный кабинет / auth
- Показ решения, контракта, графика, платежей
