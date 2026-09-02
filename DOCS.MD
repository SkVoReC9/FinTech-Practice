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

SQLite в локальном Poetry-режиме: `fintech_practice.db` (по умолчанию).  
В Docker БД — **Postgres** (сервис `db`, volume `pg-data`).  
Миграции: Alembic (`alembic/`), при старте API выполняется `upgrade head`.

| Сервис | URL / порт |
|--------|------------|
| API | `http://localhost:8080` |
| UI | `http://localhost:5173` |
| OpenAPI | `http://localhost:8080/docs` |
| Postgres | `localhost:5433` → контейнер `:5432` (user/pass/db: `fintech` / `fintech` / `fintech_practice`) |

CORS: переменная `CORS_ORIGINS`.  
`DATABASE_URL` в Compose: `postgresql+psycopg://fintech:fintech@db:5432/fintech_practice`

### Логирование

Логи пишутся **в stdout и в файл** (уровни: `INFO`, `WARNING`/`WARN`, `ERROR`).

| Параметр | По умолчанию | Описание |
|----------|--------------|----------|
| `LOG_LEVEL` | `INFO` | Минимальный уровень (`INFO` / `WARN` / `ERROR`) |
| `LOG_DIR` | `logs` | Каталог для файла |
| `LOG_FILE` | `logs/app.log` | Путь к файлу (ротация 5 MB × 3) |
| `LOG_TO_FILE` | `1` | `0` — только stdout |

**Что логируется (API):**
- HTTP: method, path, status, duration (`/health` пропущен)
- Бизнес: регистрация/вход/recover, клиент, заявка (create/submit/documents), контракт, платёж
- Ошибки: `AppError` (WARN), необработанные исключения (ERROR + traceback)

**Что логируется (Frontend):**
- Консоль браузера (`[fintech]`)
- Зеркало в API через `POST /client-logs` → тот же `logs/app.log`
- HTTP через `apiFetch`, auth/заявка, `window.onerror` / unhandledrejection

Локально: `tail -f logs/app.log`  
Docker: volume `./logs:/app/logs`, либо `docker compose logs -f api`

В Elasticsearch / Kibana смотреть data stream **`filebeat-*`** (Discover → Data View `filebeat-*`), не старый `fintech-logs-*`.

### ELK + Filebeat (опционально)

Схема как в учебном `awesomeProject`: **Filebeat читает Docker-логи контейнера `api`** → Elasticsearch → Kibana (**без Logstash**). Файл `logs/app.log` по-прежнему пишется локально для `tail -f`.

**Запуск (profile `elk`):**

```bash
docker compose --profile elk up --build
```

Обычный стенд без ELK — как раньше: `docker compose up --build`.

| Сервис | Порт хоста | URL / назначение |
|--------|------------|------------------|
| Elasticsearch | `9201` → `9200` | `http://localhost:9201` |
| Kibana | `5602` → `5601` | `http://localhost:5602` |
| Filebeat | — | docker logs контейнеров `*-api-*` → ES |

Порты хоста `9201`/`5602` — чтобы не конфликтовать с другим локальным Elastic/Kibana на `9200`/`5601`.

**Пайплайн:** stdout/stderr API в Docker → Filebeat (`elk/filebeat.yml`, input `container`) → data stream `filebeat-*` → Kibana.

**Первый просмотр в Kibana:**
1. Открыть http://localhost:5602
2. Discover / Data View: `filebeat-*` (или `logs-*`), time field `@timestamp`
3. Фильтры: `container.name`, `log_level`, `logger`, `project: fintech-practice`

**Параметры стенда ELK:** Elastic **8.15.3**, single-node, security выключен. Heap ES `512m`. Конфиг: `elk/filebeat.yml`.

На Linux перед стартом ES: `sysctl -w vm.max_map_count=262144`.

#### `POST /client-logs` → 204

```json
{
  "level": "INFO",
  "message": "ui_login_ok",
  "context": { "userId": "..." }
}
```

`level`: `INFO` | `WARN` | `ERROR`. Секретный код и пароли в логи не попадают.

Первый запуск / сброс данных:

```bash
docker compose down -v
docker compose up --build
```

### Параметры стенда

| Параметр | Значение |
|----------|----------|
| Python | **3.13+** |
| Base URL | `http://localhost:8080` |
| OpenAPI | `http://localhost:8080/docs` |
| Health | `GET /health` → `{ "status": "ok" }` |
| UI | `http://localhost:5173` |
| SQLite (локально без Docker) | `fintech_practice.db` + Alembic |
| Postgres (Docker) | сервис `db`, порт хоста `5433` |
| Kibana (profile `elk`) | `http://localhost:5602` |
| Elasticsearch (profile `elk`) | `http://localhost:9201` |
| Seed-продукты | коды `CONSUMER_CREDIT`, `MICRO_LOAN`, `CREDIT_CARD`, `AUTOCREDIT`, `IPOTEKA` (UUID при seed) |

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

### CREDIT_CARD (CARD)

| Поле | Значение |
|------|----------|
| Сумма | 10 000 … 500 000 RUB |
| Срок | 240 месяцев (20 лет, фиксировано) |
| Годовая ставка | 34–45% (случайная при submit) |

### AUTOCREDIT (AUTOCREDIT)

| Поле | Значение |
|------|----------|
| Сумма | 250 000 … 8 000 000 RUB |
| Срок | 12 … 96 месяцев (1–8 лет) |
| Годовая ставка | 10–25% (случайная при submit) |

### IPOTEKA (IPOTEKA)

| Поле | Значение |
|------|----------|
| Сумма | 500 000 … 30 000 000 RUB |
| Срок | 12 … 360 месяцев (1–30 лет) |
| Годовая ставка | 8–20% (случайная при submit) |

График: аннуитет. Деньги: `Decimal`, `ROUND_HALF_UP` до 2 знаков; остаток — на последнем платеже.

## Статусы домена

| Сущность | Значения | Примечание |
|----------|----------|------------|
| Заявка | `DRAFT` → `SUBMITTED` → `IN_CHECK` → `SCORING` → (`CLARIFICATION`) → `APPROVED` → (`DEPOSIT_LOAN` \| `REJECTED_BY_USER`) \| `REJECTED` \| `PENDING_DOCUMENTS` | После `APPROVED` клиент сам: «Получить деньги» → `DEPOSIT_LOAN` или отказ → `REJECTED_BY_USER` |
| Контракт | `ACTIVE`, `CLOSED` | Создаётся при `DEPOSIT_LOAN`; после полной оплаты — `CLOSED` |
| Платёж графика | `PENDING`, `PARTIALLY_PAID`, `OVERDUE`, `PAID` | `due_date`; просрочка → штраф 5% + пени 0.1%/день + автосписание с `payment_balance` (может быть &lt; 0) |
| Пользователь | `balance`, `payment_balance` | Кредитный (выдача) и платёжный (погашение; при просрочке уходит в минус) |

## Асинхронный кредитный конвейер

`POST /applications/{id}/submit` **только** ставит заявку в конвейер: статус `SUBMITTED`, назначаются `annual_rate` / `future_monthly`, `stage_due_at = now + delay`.

Фоновый worker (lifespan) раз в ~1 с двигает заявки с истёкшим `stage_due_at`:

`SUBMITTED` → `IN_CHECK` → `SCORING` → решение.

| Env | По умолчанию | Описание |
|-----|--------------|----------|
| `CONVEYOR_STAGE_DELAY_SEC` | `25` | Задержка между этапами (сек). В Docker задано явно. |
| `UPLOADS_DIR` | `uploads` | Корень загрузок clarification-файлов |
| `DOCUMENTS_TTL_HOURS` | `72` | TTL для IPOTEKA `PENDING_DOCUMENTS` |

Для QA/тестов: `POST /applications/{id}/conveyor/advance` (один шаг), `POST /applications/{id}/conveyor/drain` (дождаться wait/terminal). При `TESTING=1` фоновый loop не стартует.

### Движок правил (на этапе `SCORING`)

Вердикт: `PASS` | `EDGE` | `FAIL`.

**FAIL** (жёсткий отказ):

| Правило | Отказ, если | Код |
|---------|-------------|-----|
| Возраст | `age < 20` или `age > 70` | `age_out_of_range` |
| Доход | `income <= 0` | `income_not_positive` |
| Текущая нагрузка | `current_load / income > 0.65` | `current_load_exceeds_65_percent` |
| Свободный доход 25% | `(current_load + future_monthly) / income > 0.75` | `free_income_below_25_percent` |
| LOAN мин. доход | `income < 20000` | `loan_income_below_20000` |
| IPOTEKA мин. доход | `income < 100000` | `ipoteka_income_below_100000` |
| IPOTEKA своб. доход 40% | ratio `>= 0.60` | `ipoteka_free_income_below_40_percent` |

**EDGE** (запрос документов → `CLARIFICATION`), приоритет типа: `WORK_PROOF` → `NDFL_2` → `OBLIGATIONS` / `COLLATERAL_EGRN`:

| Сигнал | Зона | `clarification_type` | Что сдать |
|--------|------|----------------------|-----------|
| Возраст | 20–22 или 68–70 | `WORK_PROOF` | Документы о работе: PDF, JPEG, Word |
| LOAN / IPOTEKA доход | `[20000, 25000)` / `[100000, 120000)` | `NDFL_2` | 2-НДФЛ: PDF, Word |
| Нагрузка / своб. доход (не ипотека) | load `[0.55, 0.65]` или free `(0.65, 0.75]` | `OBLIGATIONS` | JSON: платежи + число обязательств |
| IPOTEKA free-income | `[0.50, 0.60)` | `COLLATERAL_EGRN` | Файлы `collateral` + `egrn` (PDF/JPEG/Word) |

После сдачи документов статус снова `SCORING` (с delay). Повторный EDGE не зацикливается — второй проход только `PASS`/`FAIL`.

**PASS**:

- не IPOTEKA → `APPROVED` (без контракта и без изменения `current_load`)
- IPOTEKA → `PENDING_DOCUMENTS` (`documents_due_at`); после `documents/confirm` → `APPROVED`
- Клиент из `APPROVED`: `POST .../disburse` → `DEPOSIT_LOAN` + контракт/график + **`current_load += future_monthly`** + **`user.balance += amount`**
- Клиент из `APPROVED`: `POST .../refuse` → `REJECTED_BY_USER` (контракта нет)

### Уточнения (CLARIFICATION)

| Метод | Путь | Тело |
|-------|------|------|
| POST | `/applications/{id}/clarification/obligations` | JSON `{ "monthly_payments": "123.45", "obligations_count": 2 }` |
| POST | `/applications/{id}/clarification/files` | `multipart/form-data`: повторяющиеся поля `role` + `file` (`work_proof` / `ndfl` / `collateral`+`egrn`) |

| HTTP | code |
|------|------|
| 400 | `invalid_file_type`, `clarification_files_required`, `file_role_mismatch`, `empty_file` |
| 409 | `invalid_application_status`, `invalid_clarification_type` |

### Документы (IPOTEKA, после PASS)

| Метод | Путь | Поведение |
|-------|------|-----------|
| POST | `/applications/{id}/documents/confirm` | из `PENDING_DOCUMENTS` → `APPROVED` (без контракта) |
| POST | `/applications/{id}/documents/decline` | → `REJECTED`, reason `documents_declined` |
| POST | `/applications/{id}/disburse` | из `APPROVED` → `DEPOSIT_LOAN` + контракт/график + load + кредитный баланс |
| POST | `/applications/{id}/refuse` | из `APPROVED` → `REJECTED_BY_USER` |

TTL на GET / confirm / decline → `REJECTED` + `documents_ttl_expired`.

## Спецификация API

### Продукты

#### `GET /products` → 200

Массив продуктов. Поля элемента:

`id`, `code`, `name`, `product_type` (`CREDIT` \| `LOAN` \| `CARD` \| `AUTOCREDIT` \| `IPOTEKA`), `min_amount`, `max_amount`, `min_term`, `max_term`, `term_unit` (`MONTH` \| `DAY`), `min_annual_rate`, `max_annual_rate`

#### `GET /products/{product_id}` → 200

Один продукт (те же поля).

| HTTP | code |
|------|------|
| 404 | `product_not_found` |

### Пользователи

Идентичность для UI. При регистрации создаётся связанный `Client` (кредитый профиль для underwriting). Секретный код хранится как хеш; plaintext возвращается **только** в ответах register/recover. JWT нет (сессия на клиенте в `localStorage`).

#### `POST /users/register` → **201**

```json
{
  "email": "user@example.com",
  "full_name": "Иван Иванов",
  "age": 35,
  "income": "100000.00",
  "obligations": "10000.00"
}
```

Ограничения: `age` 18–100; `income` ≥ 0; `obligations` ≥ 0 (текущие обязательства → `client.current_load`). Email нормализуется в lower-case.

Ответ:

```json
{
  "user": {
    "id": "<uuid>",
    "email": "user@example.com",
    "full_name": "Иван Иванов",
    "age": 35,
    "income": "100000.00",
    "obligations": "10000.00",
    "balance": "0.00",
    "payment_balance": "0.00",
    "client_id": "<uuid>"
  },
  "secret_code": "A1B2C3D4",
  "client_id": "<uuid>"
}
```

`balance` — кредитный баланс (зачисление суммы при `DEPOSIT_LOAN`). `payment_balance` — платёжный баланс для погашения (пополнение по клику на сумму или при нехватке).

Клиенту выставляется `credit_rating=700` (заглушка до скоринга).

| HTTP | code |
|------|------|
| 409 | `email_already_registered` |

#### `POST /users/login` → 200

```json
{ "email": "user@example.com", "secret_code": "A1B2C3D4" }
```

Ответ: `{ "user": UserOut }`

| HTTP | code |
|------|------|
| 401 | `invalid_credentials` |

#### `POST /users/recover` → 200

```json
{ "email": "user@example.com" }
```

Генерирует **новый** секретный код (письма нет — код в ответе, для учебного стенда).

Ответ: `{ "user": UserOut, "secret_code": "…" }`

| HTTP | code |
|------|------|
| 404 | `user_not_found` |

#### `GET /users/{user_id}` → 200

`UserOut` (включая `balance`, `payment_balance`) или 404 `user_not_found`.

#### `POST /users/{user_id}/payment-balance/top-up` → 200

```json
{ "amount": "1000.00" }
```

Увеличивает `payment_balance`. Карточные данные в API **не** передаются (UI-theater).

| HTTP | code |
|------|------|
| 400 | `invalid_amount` |
| 404 | `user_not_found` |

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
  "term": 12,
  "car_condition": null,
  "insurance_osago": null,
  "insurance_kasko": null,
  "grace_period": null,
  "property_amount": null,
  "down_payment": null,
  "property_kind": null,
  "offer_snapshot": {
    "offer_id": "cc-1",
    "title": "Кредит наличными",
    "lender_kind": "bank",
    "lender_id": "sber",
    "lender_name": "Сбер",
    "rate_from": "20.9000",
    "rate_to": "25.9000",
    "amount_from": "30000.00",
    "amount_to": "1500000.00",
    "term_from": 12,
    "term_to": 60,
    "term_unit": "MONTH",
    "note": "Без залога",
    "badge": "Популярное",
    "product_code": "CONSUMER_CREDIT",
    "product_type": "CREDIT",
    "product_name": "Потребительский кредит",
    "product_description": "10 000,00 ₽ – 2 000 000,00 ₽ · 6–60 мес.",
    "product_min_amount": "10000.00",
    "product_max_amount": "2000000.00",
    "product_min_term": 6,
    "product_max_term": 60,
    "product_term_unit": "MONTH",
    "product_min_annual_rate": "20.0000",
    "product_max_annual_rate": "28.0000"
  }
}
```

`amount` > 0, `term` > 0; дополнительно — в диапазоне продукта **и** в лимитах `offer_snapshot` (`amount_from`…`amount_to`, `term_from`…`term_to`).

`offer_snapshot` **обязателен**: снимок предложения банка/МФО и продукта, как видел пользователь на витрине.

Продукт-специфичные поля (опциональны в схеме, **обязательны** при create для соответствующего типа):

| Продукт | Поля | Правило |
|---------|------|---------|
| AUTOCREDIT | `car_condition` (`NEW` \| `USED` \| `ANY`), `insurance_osago`, `insurance_kasko` | Хотя бы один флаг страховки `true` |
| CARD | `grace_period` (bool) | `amount` = лимит |
| IPOTEKA | `property_amount`, `down_payment`, `property_kind` (`SECONDARY` \| `NEWBUILD`) | `property_amount > down_payment > 0`; сервер **перезаписывает** `amount = property_amount − down_payment` |
| CREDIT / LOAN | — | Лишние поля игнорируются (`null`) |

Ответ `ApplicationOut`: плюс `offer_snapshot` (или `null` у старых записей), `id`, `client_id`, `product_id`, `amount`, `term`, `status` (`DRAFT`), …

| HTTP | code |
|------|------|
| 400 | `amount_out_of_range`, `term_out_of_range`, `amount_outside_offer`, `term_outside_offer`, `validation_error` |
| 404 | `client_not_found`, `product_not_found` |
| 422 | нет / невалидный `offer_snapshot` |

#### `GET /applications/{application_id}` → 200

| HTTP | code |
|------|------|
| 404 | `application_not_found` |

#### `GET /applications?client_id=` → 200

Список заявок клиента.

#### `GET /users/{user_id}/applications` → 200

Список заявок пользователя (через `user.client_id`).

#### `POST /applications/{application_id}/submit` → 200

Тело пустое. Ответ: `ApplicationOut` со статусом **`SUBMITTED`**, заполненными `annual_rate`, `future_monthly`, `stage_due_at`. Дальше — конвейер.

| HTTP | code |
|------|------|
| 409 | `invalid_application_status` (не `DRAFT`) |
| 404 | `application_not_found` |

#### `POST /applications/{application_id}/conveyor/advance` → 200

Один шаг конвейера (QA).

#### `POST /applications/{application_id}/conveyor/drain` → 200

Прогон до `CLARIFICATION` / `PENDING_DOCUMENTS` / `APPROVED` / `REJECTED` (QA/тесты).

`ApplicationOut` дополнительно: `stage_due_at`, `clarification_type`, `clarification_message`, `clarification_satisfied`, `clarification_monthly_payments`, `clarification_obligations_count`, `created_at`, `events[]`, `clarification_files[]`, `decision_reasons` (коды), `decision_reasons_ru` (русские фразы для UI).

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

Массив `ScheduleItemOut`: `id`, `contract_id`, `period_number`, `payment_amount`, `principal_amount`, `interest_amount`, `remaining_balance`, `paid_amount`, `status`, `due_date`, `fine_amount`, `penalty_amount`, `remaining_due`, `overdue`

При GET начисляются штраф/пени по просроченным (без списания с баланса).

| HTTP | code |
|------|------|
| 404 | `schedule_not_found` (пустой график / нет контракта) |

#### `POST /contracts/{contract_id}/overdue/process` → 200

Query: `as_of` (дата, опционально) — для QA «сдвинуть сегодня».  
Аккрует штраф/пени и **автосписывает** `remaining_due` с `payment_balance` (`allow_negative`). Ответ: `{ "processed": N }`.

`future_monthly` (нагрузка для скоринга): для `MONTH` — аннуитетный платёж; для `DAY` — **один balloon** (тело + простые проценты за срок).

#### `GET /contracts/{contract_id}/early-repayment/quote` → 200

Query: `as_of` (дата, опционально).  
Ответ: `remaining_principal`, `unpaid_interest` (% с `last_payment_at`), `max_amount`, `as_of`.

#### `POST /contracts/{contract_id}/early-repayment` → **201**

Тело: `{ "amount": "1000.00", "user_id": "...", "as_of": "YYYY-MM-DD" }` (as_of опционально).  
Списывает с `payment_balance`. Порядок: **проценты → тело**. Пересчитывает открытый график. При полном погашении — `CLOSED`.

| HTTP | code |
|------|------|
| 409 | `insufficient_payment_balance`, `contract_owner_mismatch`, `contract_not_active` |
| 400 | `payment_exceeds_early_max`, `invalid_payment_amount` |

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

#### `POST /contracts/{contract_id}/payments/from-balance` → **201**

```json
{ "amount": "1000.00", "user_id": "<uuid>" }
```

Сначала списывает сумму с `user.payment_balance`, затем проводит платёж как выше. `user.client_id` должен совпадать с `contract.client_id`.

| HTTP | code |
|------|------|
| 409 | `insufficient_payment_balance`, `contract_owner_mismatch`, … (как у payments) |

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

- Frontend: React + Vite + `react-router-dom`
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

### Маршруты

| Путь | Экран |
|------|--------|
| `/?tab=credit\|loan\|ipoteka\|autocredit` | Каталог по типу (по умолчанию `credit`; карты в «Кредиты») |
| `/products/:productId` | Параметры продукта + **раскрываемые** предложения банков/МФО → оформление заявки по офферу |
| `/profile` | ЛК: заявки + фильтры (тип / сумма / статус) |
| `/profile/applications/:applicationId` | Карточка: снимок оффера, статус, таймлайн, clarification / документы IPOTEKA |

Навигация: логотип / `/` — **все** продукты; вкладки **Кредиты / Займы / Ипотека / Автокредит** фильтруют (`/?tab=…`); ЛК активен; «Работа с обращениями» и «Документы» — disabled.

Картинки: `frontend/public/products/` (`credit`, `loan`, `card`, `autocredit`, `ipoteka`).

### Формы по продуктам (UI)

| Продукт | Поля | Под формой |
|---------|------|------------|
| Кредит | Сумма, срок (мес.) | Приблизительный платёж (ставка = середина диапазона продукта, аннуитет) |
| Займ | Сумма, срок (дн.) | — |
| Автокредит | Сумма, срок, авто (новый / с пробегом / любой), ОСАГО / КАСКО (нужен хотя бы один) | — |
| Карта | Сумма лимита, грейс-период да/нет | — |
| Ипотека | Сумма недвижимости, ПВ, сумма кредита (readonly), **срок (мес.)**, вторичка / новостройка | — |

Под формой: **предложения партнёров** (до 20). Карточка **раскрывается** по клику: детали + кнопка **«Оформить заявку по предложению»**. Подсветка: все — светло-зелёная рамка; подходящие под параметры — бирюзовая. Для микрозайма — логотипы МФО.

### Auth и заявка (UI)

1. Раскрыть оффер → в карточке задать **сумму и срок** в лимитах предложения → **Оформить заявку по предложению**.
2. Если в `localStorage` есть сессия (`fintech_session`) — `POST /applications` (с `offer_snapshot`) + `POST .../submit`.
3. Иначе модалка: **Вход** / **Регистрация** / **Восстановление**.
4. После регистрации/восстановления UI один раз показывает `secret_code` — его нужно сохранить.
5. В хедере: email + **Выйти**.
6. Поле `accessToken` в сессии зарезервировано под будущий JWT (сейчас `null`).
7. При **DEPOSIT_LOAN** (кнопка «Получить деньги») сервер увеличивает `client.current_load` на `future_monthly` и **`user.balance` (кредитный)** на `amount`.
8. В шапке ЛК и в карточке заявки **платёжный баланс кликабелен** → форма пополнения (3‑D Secure theater). Форма также открывается при нехватке средств для оплаты. Займы: вкладки «График» (1 платёж) и «Частично-досрочное».
9. При отказе UI показывает `decision_reasons_ru` (русские фразы); в API также остаются коды `decision_reasons`.

### Что доступно в v0.1.16

- DAY: один платёж (простые %), вкладка частично-досрочного
- Пополнение баланса по клику / при нехватке
- Просрочка, выдача, 3DS, офферы, конвейер

### Что недоступно

- Вкладки «Работа с обращениями» и «Документы»
- Уменьшение `current_load` при закрытии контракта
- Рассылка кода на почту (recover отдаёт код в API)
- Реальная эквайринговая оплата (карта не уходит на сервер)
- Редактирование профиля пользователя
