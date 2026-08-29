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
| SQLite (локально без Docker) | `fintech_practice.db` + Alembic |
| Postgres (Docker) | сервис `db`, см. выше |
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
| Заявка | `DRAFT` → `SUBMITTED` → `IN_CHECK` → `SCORING` → (`CLARIFICATION`) → `APPROVED` \| `REJECTED` \| `PENDING_DOCUMENTS` | Асинхронный конвейер с задержками; `CLARIFICATION` — запрос доп. документов; IPOTEKA после PASS → `PENDING_DOCUMENTS` |
| Контракт | `ACTIVE`, `CLOSED` | При одобрении — `ACTIVE`; после полной оплаты — `CLOSED` |
| Платёж графика | `PENDING`, `PARTIALLY_PAID`, `PAID` | |

## Асинхронный кредитный конвейер

`POST /applications/{id}/submit` **только** ставит заявку в конвейер: статус `SUBMITTED`, назначаются `annual_rate` / `future_monthly`, `stage_due_at = now + delay`.

Фоновый worker (lifespan) раз в ~1 с двигает заявки с истёкшим `stage_due_at`:

`SUBMITTED` → `IN_CHECK` → `SCORING` → решение.

| Env | По умолчанию | Описание |
|-----|--------------|----------|
| `CONVEYOR_STAGE_DELAY_SEC` | `5` | Задержка между этапами (сек) |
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

- не IPOTEKA → `APPROVED` + контракт/график
- IPOTEKA → `PENDING_DOCUMENTS` (`documents_due_at`)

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
| POST | `/applications/{id}/documents/confirm` | из `PENDING_DOCUMENTS` → `APPROVED` + контракт/график |
| POST | `/applications/{id}/documents/decline` | → `REJECTED`, reason `documents_declined` |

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
    "client_id": "<uuid>"
  },
  "secret_code": "A1B2C3D4",
  "client_id": "<uuid>"
}
```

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

`UserOut` или 404 `user_not_found`.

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
  "property_kind": null
}
```

`amount` > 0, `term` > 0; дополнительно — в диапазоне продукта.

Продукт-специфичные поля (опциональны в схеме, **обязательны** при create для соответствующего типа):

| Продукт | Поля | Правило |
|---------|------|---------|
| AUTOCREDIT | `car_condition` (`NEW` \| `USED` \| `ANY`), `insurance_osago`, `insurance_kasko` | Хотя бы один флаг страховки `true` |
| CARD | `grace_period` (bool) | `amount` = лимит |
| IPOTEKA | `property_amount`, `down_payment`, `property_kind` (`SECONDARY` \| `NEWBUILD`) | `property_amount > down_payment > 0`; сервер **перезаписывает** `amount = property_amount − down_payment` |
| CREDIT / LOAN | — | Лишние поля игнорируются (`null`) |

Ответ `ApplicationOut`: `id`, `client_id`, `product_id`, `amount`, `term`, `status` (`DRAFT`), `annual_rate` (`null`), `future_monthly` (`null`), `decision_reasons` (`[]`), `documents_due_at` (`null`), `documents_provided` (`false`), плюс те же продукт-поля (`car_condition`, `insurance_*`, `grace_period`, `property_*`)

| HTTP | code |
|------|------|
| 400 | `amount_out_of_range`, `term_out_of_range`, `validation_error` |
| 404 | `client_not_found`, `product_not_found` |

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

`ApplicationOut` дополнительно: `stage_due_at`, `clarification_type`, `clarification_message`, `clarification_satisfied`, `clarification_monthly_payments`, `clarification_obligations_count`, `created_at`, `events[]`, `clarification_files[]`.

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
| `/` | Каталог: плитки продуктов с картинками |
| `/products/:productId` | Форма продукта + предложения + **Оформить заявку** (auth при необходимости) |
| `/profile` | Личный кабинет: список заявок пользователя |
| `/profile/applications/:applicationId` | Карточка заявки: статус, таймлайн, clarification / документы IPOTEKA |

Картинки: `frontend/public/products/` (`credit`, `loan`, `card`, `autocredit`, `ipoteka`).

### Формы по продуктам (UI)

| Продукт | Поля | Под формой |
|---------|------|------------|
| Кредит | Сумма, срок (мес.) | Приблизительный платёж (ставка = середина диапазона продукта, аннуитет) |
| Займ | Сумма, срок (дн.) | — |
| Автокредит | Сумма, срок, авто (новый / с пробегом / любой), ОСАГО / КАСКО | — |
| Карта | Сумма лимита, грейс-период да/нет | — |
| Ипотека | Сумма недвижимости, ПВ, сумма кредита (readonly = недвижимость − ПВ), вторичка / новостройка | — |

Под формой: **предложения партнёров** (до 20). Все карточки со **светло-зелёной** рамкой; после изменения параметров формы подходящие подсвечиваются **бирюзовым** (список не скрывается). Для микрозайма — логотипы МФО.

### Auth и заявка (UI)

1. Кнопка **Оформить заявку** на форме продукта.
2. Если в `localStorage` есть сессия (`fintech_session`) — `POST /applications` + `POST .../submit` (конвейер).
3. Иначе модалка: **Вход** / **Регистрация** / **Восстановление**.
4. После регистрации/восстановления UI один раз показывает `secret_code` — его нужно сохранить.
5. В хедере: email + **Выйти**.
6. Поле `accessToken` в сессии зарезервировано под будущий JWT (сейчас `null`).

### Что доступно в v0.1.8

- Каталог из `GET /products` (5 плиток)
- Формы продуктов + подсветка офферов
- Регистрация/вход/recover пользователей
- Создание + submit заявки из UI (конвейер)
- Личный кабинет: список заявок, карточка, таймлайн, clarification (файлы / обязательства), IPOTEKA documents
- Асинхронный конвейер статусов с EDGE-запросом документов
- Логирование API + UI (stdout + `logs/app.log`, `POST /client-logs`)

### Что недоступно

- Часть вкладок навигации — disabled (кроме каталога и ЛК)
- Показ контракта / графика / платежей в UI
- Рассылка кода на почту (recover отдаёт код в API)
- Редактирование профиля пользователя
