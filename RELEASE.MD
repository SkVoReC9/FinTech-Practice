# RELEASE.MD

## 0.1.16 — DAY: один платёж + частично-досрочное + форма пополнения по клику

### Changes

- **DAY/МФО график**: один платёж в конце срока (простые %: `тело + тело×(ставка/365)×дней`), не N дневных аннуитетов
- **Частично-досрочное**: вкладка в карточке займа/кредита; списание **сначала % с последней оплаты, потом тело**; API `GET/POST .../early-repayment`
- Форма пополнения `payment_balance` **не всегда на экране** — только по клику на платёжный баланс (ЛК / заявка) или при нехватке средств для оплаты
- Контракт: `remaining_principal`, `unpaid_interest`, `last_payment_at`; миграция `a7b8c9d0e1f2`

### Impact for QA

- `alembic upgrade head` / пересборка api+web
- Займ 20k/7д: в графике **1** строка, due = дата выдачи + 7; `future_monthly` ≈ 21.3k (не ~89k)
- Вкладка «Частично-досрочное»: quote показывает начисленные % и тело; частичная сумма уменьшает тело, график пересобирается
- Пополнение: клик по сумме платёжного баланса → форма 3DS; кнопка «Оплатить» при нулевом балансе открывает форму без списания

## 0.1.15 — Фикс МФО-нагрузки + просрочка (штраф/пени/минус)

### Changes

- **Фикс DAY/MFO**: `future_monthly` для займа ≤30 дней = сумма графика (полная выплата), а не `дневной_аннуитет × 30` (из‑за этого 20 000 / 7 дн / 354% давало ~89 000)
- Просрочка: `due_date` на платежах; статус `OVERDUE`; штраф **5%** разово; пени **0.1%/день**
- Автосписание просрочки с `payment_balance` **с уходом в минус**; фоновый job + `POST /contracts/{id}/overdue/process`
- UI: красные строки просрочки; красный платёжный баланс при минусе
- Миграция `f6a7b8c9d0e1`

### Impact for QA

- `alembic upgrade head` / пересборка api+web
- Займ 20k/7д: `future_monthly` ≈ 20–25k (не ~89k); в карточке подпись «Нагрузка за срок займа»
- Просрочка: `POST /contracts/{id}/overdue/process?as_of=YYYY-MM-DD` (дата после due) → штраф/пени, `payment_balance < 0`, платёж `PAID`
- График: колонки срок / штраф / пени / к оплате

## 0.1.14 — Медленный конвейер + лоадер с ротацией офферов

### Changes

- `CONVEYOR_STAGE_DELAY_SEC` по умолчанию **25** сек (и в `docker-compose` для api)
- UI: во время `SUBMITTED` / `IN_CHECK` / `SCORING` — лоадер и сменяющиеся **советы** по кредитам/займам
- Экран «заявка принята» сам опрашивает статус и показывает лоадер до решения

### Impact for QA

- Пересобрать `api` + `web`
- Полный прогон без `/conveyor/drain` ≈ 25×3 ≈ **~75 сек** до APPROVED/REJECTED
- Для быстрых автотестов по-прежнему `TESTING=1` + `/conveyor/drain` (без ожидания delay)
- Ускорить вручную: `CONVEYOR_STAGE_DELAY_SEC=5` в env
- Под лоадером ротируются советы (не офферы банков)

## 0.1.13 — Каталог «все», форма в оффере, русские причины отказа

### Changes

- Главная `/` без `?tab=` показывает **все** плитки продуктов; вкладки Кредиты/Займы/Ипотека/Автокредит фильтруют
- В раскрытом предложении банка — поля **сумма/срок** в лимитах оффера (синхрон с формой выше)
- `DecisionReason` ENUM + `decision_reasons_ru` в `ApplicationOut` (понятные фразы для UI); коды в `decision_reasons` без изменений для тестов/логов

### Impact for QA

- Открыть `/` — видны все продукты; `/?tab=loan` — только займы
- Раскрыть оффер → задать сумму точечно в карточке → оформить
- После REJECTED в карточке заявки — русские причины, не `free_income_below_…`

## 0.1.12 — Выдача денег, два баланса, оплата графика

### Changes

- Статусы заявки: `DEPOSIT_LOAN` (деньги выданы), `REJECTED_BY_USER` (отказ клиента после одобрения)
- Из `APPROVED` только по действию пользователя: `POST /applications/{id}/disburse` или `POST /applications/{id}/refuse`
- Контракт, график и `current_load += future_monthly` создаются/начисляются на **disburse**, не на APPROVED
- У пользователя поля `balance` (кредитный, старт `0.00`, `+= amount` при выдаче) и `payment_balance` (платёжный)
- API: `POST /users/{id}/payment-balance/top-up`, `POST /contracts/{id}/payments/from-balance`
- ЛК: оба баланса рядом с шапкой; в карточке одобренной заявки — «Получить деньги» / «Отказаться»
- После выдачи: форма пополнения картой (Luhn/3DS theater из awesomeProject) + таблица графика с оплатой с платёжного баланса
- **UX 3‑D Secure как в awesomeProject**: «Связываемся с банком…» → модальное ACS-окно → push-toast с SMS-кодом
- **Витрина**: раскрытие предложения банка ограничивает min/max суммы и срока формы лимитами оффера
- Миграция Alembic `e5f6a7b8c9d0`

### Impact for QA

- `alembic upgrade head` / пересборка `api` + `web`
- После скоринга статус `APPROVED` **без** контракта; контракт появляется только после «Получить деньги»
- Отказ → `REJECTED_BY_USER`, баланс не меняется
- Disburse: `GET /users/{id}` — `balance` = сумма заявки; `GET /clients/{id}` — `current_load` вырос
- Пополнить платёжный баланс картой: после «Оплатить» ждите модалку и toast справа сверху с кодом → подтвердить
- Недостаточно `payment_balance` → `insufficient_payment_balance`
- Витрина: раскрыть оффер → поля суммы/срока выше показывают лимиты предложения (можно выбрать большую сумму внутри оффера)

## 0.1.11 — Fix: логи после Alembic

### Changes

- Alembic `fileConfig` больше не затирает handlers логгера `fintech` при старте API
- После `init_db()` вызывается `setup_logging(force=True)`
- В DOCS уточнено: в Kibana смотреть `filebeat-*`, не `fintech-logs-*`

### Impact for QA

- Пересобрать API: `docker compose up --build api` (или полный up)
- После запросов к API строки появляются в `logs/app.log` и `docker compose logs api`
- ELK: `docker compose --profile elk up --build` → Kibana http://localhost:5602 → Discover `filebeat-*`

## 0.1.10 — Витрина: офферы банков, вкладки, ЛК-фильтры, нагрузка при одобрении

### Changes

- Верхние **продуктовые вкладки** открыты: Кредиты / Займы / Ипотека / Автокредит (`/?tab=…`); каталог фильтруется по типу (карты — во вкладке «Кредиты»)
- Заявка оформляется **из раскрытого предложения банка/МФО**; в API обязателен `offer_snapshot` (название, ставка, лимиты, описание продукта и оффера)
- ЛК: в списке и карточке заявки показывается снимок предложения; фильтры по **типу продукта**, **сумме** (от/до) и **статусу**
- При переходе в `APPROVED` к `client.current_load` добавляется `future_monthly` заявки (учёт обязательства в скоринге следующих заявок)
- Миграция Alembic `d4e5f6a7b8c9` (`applications.offer_snapshot`)
- Ипотека: в форме добавлен срок (мес.), чтобы согласовать лимиты офферов

### Impact for QA

- Нужен `alembic upgrade head` / пересборка Docker
- Сценарий: вкладка → плитка → параметры → **раскрыть оффер** → «Оформить заявку по предложению»
- Без выбранного оффера / без `offer_snapshot` create → 422
- Сумма/срок вне лимитов оффера → `amount_outside_offer` / `term_outside_offer`
- После APPROVED: `GET /clients/{id}` — `current_load` вырос на `future_monthly`; следующая заявка может уйти в EDGE/FAIL по нагрузке
- ЛК: вкладки типов, фильтр суммы и статуса; в карточке блок «Предложение на момент подачи»
- Автокредит: без ОСАГО/КАСКО кнопка заявки неактивна

## 0.1.9 — ELK + Filebeat (сбор логов)

### Changes

- Docker Compose profile **`elk`**: Elasticsearch 8.15.3, Kibana, Filebeat (**без Logstash**)
- Схема как в `awesomeProject`: Filebeat `type: container` читает Docker-логи `*-api-*` → ES data stream `filebeat-*`
- Конфиг: `elk/filebeat.yml`; dissect полей `log_level` / `logger` / `log_message`
- Security Elastic Stack **выключен**; ES heap 512m; порты хоста **9201** / **5602**

### Impact for QA

- Без ELK: `docker compose up --build` как раньше
- С логами в Kibana: `docker compose --profile elk up --build` → http://localhost:5602
- ES: http://localhost:9201 ; смотреть `filebeat-*` (не `fintech-logs-*`)
- Нужен доступ Filebeat к `/var/lib/docker/containers` и `docker.sock` (как в соседнем стенде)
- На Linux может понадобиться `vm.max_map_count≥262144`
- RAM: ELK заметно тяжелее обычного стенда (~1–1.5+ GB без Logstash)

## 0.1.8 — Асинхронный конвейер заявок + личный кабинет

### Changes

- Статусы конвейера: `SUBMITTED` → `IN_CHECK` → `SCORING` → (`CLARIFICATION`) → `APPROVED` / `REJECTED` / `PENDING_DOCUMENTS`
- Фоновый worker с задержкой этапа (`CONVEYOR_STAGE_DELAY_SEC`, по умолчанию 5 сек)
- EDGE-скоринг запрашивает документы: `WORK_PROOF`, `NDFL_2`, `OBLIGATIONS`, `COLLATERAL_EGRN`
- API: список заявок пользователя/клиента, clarification files/obligations, `conveyor/advance|drain`
- UI: вкладка «Личный кабинет», список и карточка заявки, опрос статуса, загрузка документов
- После оформления продукта: create + submit; ссылка в ЛК
- Миграция Alembic `c3d4e5f6a7b8`; зависимость `python-multipart`

### Impact for QA

- `submit` сразу возвращает **`SUBMITTED`**, не финальное решение — ждать конвейер или вызвать `/conveyor/drain`
- Воспроизвести EDGE: возраст 21 / доход LOAN 22k / нагрузка 60% / ипотека free-income 50–60%
- Проверить отказ неверного формата файла (например PNG для 2-НДФЛ → `invalid_file_type`)
- В ЛК: смена статусов ~каждые 5 сек; блок clarification по типу; IPOTEKA confirm/decline
- Нужен `alembic upgrade head` / пересборка Docker; файлы в `uploads/` (gitignore)

## 0.1.7 — Логирование API + Frontend

### Changes

- API: структурированные логи в **stdout** и файл `logs/app.log` (уровни INFO / WARNING / ERROR)
- HTTP middleware: method, path, status, duration; `AppError` и необработанные исключения
- Бизнес-события в сервисах: user / client / application / contract / payment
- UI: logger в консоль браузера + отправка в `POST /client-logs` (те же файл/stdout на API)
- Env: `LOG_LEVEL`, `LOG_DIR`, `LOG_FILE`, `LOG_TO_FILE`

### Impact for QA

- Смотреть логи: консоль `uvicorn` / `docker compose logs api` **и** файл `logs/app.log` (volume в Compose)
- Ошибки UI (failed fetch, auth, create application) появляются в том же файле с префиксом `frontend`
- Секретный код в логи **не** пишется
- Тесты не пишут файл (`TESTING=1`)

## 0.1.6 — Пользователи + оформление заявки из UI

### Changes

- Модуль **`user`**: регистрация / вход / восстановление секретного кода, таблица `users` (Alembic `b2c3d4e5f6a7`)
- При регистрации создаётся связанный **Client** (скоринг-профиль: ФИО, возраст, доход, обязательства → `current_load`, `credit_rating=700` заглушка)
- Секретный код 8 символов показывается **один раз** при register/recover (хеш в БД); JWT нет, задел `accessToken` в session UI
- UI: модалка auth, сессия в `localStorage`, кнопка **Оформить заявку** на форме продукта
- Офферы: все видны сразу (светло-зелёная рамка); после правки формы подходящие — **бирюзовым** (без скрытия остальных)

### Impact for QA

- Нужна миграция / перезапуск API (`alembic upgrade head` или `docker compose up --build`)
- Сценарий: каталог → продукт → параметры → Оформить → регистрация (сохранить код!) → заявка `DRAFT`
- Повторный вход: email + код; забыли код → Восстановление (новый код в ответе API/UI, письма нет)
- Выход чистит `localStorage`; без сессии снова модалка
- Дубликат email → 409 `email_already_registered`
- Неверный код → 401 `invalid_credentials`

## 0.1.5 — Плитки продуктов + AUTOCREDIT + поля форм

### Changes

- Seed/тип продукта **`AUTOCREDIT`**: 250 000–8 000 000, срок 12–96 мес., ставка 10–25%
- Поля заявки (API/DB, Alembic `a1b2c3d4e5f6`): `car_condition`, `insurance_osago`, `insurance_kasko`, `grace_period`, `property_amount`, `down_payment`, `property_kind`
- Create: валидация по типу продукта; для IPOTEKA `amount = property_amount − down_payment`
- Underwriting: AUTOCREDIT как CREDIT
- UI: каталог-плитки с картинками, `react-router` (`/` → `/products/:id`), формы по продуктам **без submit**
- Под формой: до 20 предложений банков/МФО; фильтр по параметрам формы; подходящие — светло-зелёная рамка
- Картинки в `frontend/public/products/`

### Impact for QA

- После обновления: миграция Alembic + перезапуск API (seed синхронизирует параметры продуктов, в т.ч. max AUTOCREDIT **8 000 000**); при чистом стенде — `docker compose down -v && up --build`
- Каталог UI: сетка белых плиток (2 колонки) как витрина — заголовок/описание слева, кнопка «Подобрать», иллюстрация справа снизу; 5 продуктов
- Формы только UI (заявка через API отдельно)
- `POST /applications` для AUTOCREDIT/CARD/IPOTEKA требует новые поля (см. DOCS.MD)
- Кредит в UI: под формой приблизительный платёж по средней ставке
- На `/products/:id` — список партнёрских офферов (банки / МФО); клик по офферу пока ничего не делает
- Старая клиентская форма UI не используется

## 0.1.4 — Postgres in Docker + Alembic

### Changes

- Docker Compose: сервис **Postgres 16** (`db`), API на `postgresql+psycopg://…`
- Проброс Postgres на хост: **`5433:5432`** (чтобы не конфликтовать с другим приложением на `5432`)
- Зависимости: `psycopg[binary]`, `alembic`
- Миграции в `alembic/versions/`; при старте API — `alembic upgrade head`, затем seed
- Локальный Poetry по умолчанию может оставаться на SQLite; тесты — in-memory SQLite

### Impact for QA

- Подъём: `docker compose down -v && docker compose up --build` (сброс volume `pg-data` чистит данные)
- Порты: API `8080`, UI `5173`, Postgres с хоста **`5433`** (внутри сети Docker по-прежнему `db:5432`)
- Ошибка `no column named documents_due_at` на старом SQLite-volume больше не актуальна для Docker-пути
- Схему менять через новые Alembic-ревизии, не надеясь на `create_all` для существующих БД

## 0.1.3 — CREDIT_CARD + IPOTEKA + PENDING_DOCUMENTS

### Changes

- Типы продуктов `CARD`, `IPOTEKA`; seed `CREDIT_CARD`, `IPOTEKA`
- Статус заявки `PENDING_DOCUMENTS`; поля `documents_due_at`, `documents_provided`
- Underwriting: CARD как CREDIT; IPOTEKA — доход ≥ 100 000 и свободный доход > 40%
- API: `POST .../documents/confirm`, `POST .../documents/decline`; TTL документов 72ч (`DOCUMENTS_TTL_HOURS`)
- UI: отображение четырёх офферов (документы в UI пока нет)

### Impact for QA

- После обновления **сбросить БД** (новые колонки applications)
- Каталог: 4 продукта; карта — term всегда 240
- IPOTEKA after submit (pass) → `PENDING_DOCUMENTS`, контракта нет до `documents/confirm`
- Decline / TTL → `REJECTED` с `documents_declined` / `documents_ttl_expired`
- Негатив IPOTEKA: `ipoteka_income_below_100000`, `ipoteka_free_income_below_40_percent`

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
