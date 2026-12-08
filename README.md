# Предсказание курса акций (задание по БД)

Учебный проект: ETL исторических котировок в PostgreSQL, прогноз цены моделью ARIMA
и веб-интерфейс на Streamlit.

Подробное описание устройства проекта (слои, функции, схема БД) — в
[ARCHITECTURE.md](ARCHITECTURE.md).

## Стек

| Слой | Технология |
|---|---|
| Хранилище | PostgreSQL 14+ |
| ETL | Python, `yfinance` |
| Модель | `statsmodels` (ARIMA), наивный бейзлайн |
| UI | Streamlit + Plotly |

## Структура проекта

```
.
├── app.py                 # Streamlit-интерфейс
├── etl/
│   ├── db.py              # конфигурация подключения к БД
│   ├── load_prices.py     # загрузка OHLCV из Yahoo Finance
│   └── predict.py         # обучение модели, прогноз, бэктест
├── sql/
│   ├── schema.sql         # таблицы, индексы, view latest_predictions
│   └── seed_tickers.sql   # справочник 30 тикеров
├── ARCHITECTURE.md        # архитектура, функции, схема БД
├── Dockerfile
├── docker-compose.yml
├── Makefile
└── requirements.txt
```

## Требования

Выберите один из двух способов запуска.

* **Способ A — Docker (рекомендуется для Windows):** Docker Desktop (на Windows — с включённым WSL 2).
  Python и PostgreSQL ставить не нужно.
* **Способ B — локально:** Python 3.10+ и PostgreSQL 14+.
* Интернет нужен для шага ETL (Yahoo Finance). В некоторых сетях Yahoo Finance недоступен
  без VPN (см. раздел «Решение проблем»).
* Все команды выполняются **из корня проекта** (папка, где лежит `docker-compose.yml`).

## Быстрый старт (macOS / Linux)

Требуется Python 3.10+ (проверьте: `python3 --version`). PostgreSQL удобно поставить
через Homebrew — на нём проект и проверялся:

```bash
brew install postgresql@16
brew services start postgresql@16
```

```bash
# 1. База данных
createdb stock_prediction
psql -d stock_prediction -f sql/schema.sql
psql -d stock_prediction -f sql/seed_tickers.sql

# 2. Зависимости
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Данные (≈15 сек на 30 тикеров)
python -m etl.load_prices --period 5y

# 4. Интерфейс
python -m streamlit run app.py        # http://localhost:8501
```

> Если `createdb` недоступен или требует пароль — задайте параметры `DB_*`
> (см. «Конфигурация БД»).

Через `make` (только macOS / Linux; в Windows `make` по умолчанию нет):

```bash
make install && make db && make etl && make run
```

## Windows (PowerShell)

### Способ A: Docker Desktop

1. Установите и запустите Docker Desktop, дождитесь статуса **Engine running**.
   После установки откройте новое окно PowerShell (чтобы обновился `PATH`).
2. Перейдите в корень проекта и выполните:

```powershell
cd "C:\путь\к\stock_prediction"
docker compose up --build -d
Get-Content sql/schema.sql | docker compose exec -T db psql -U stock -d stock_prediction
Get-Content sql/seed_tickers.sql | docker compose exec -T db psql -U stock -d stock_prediction
docker compose exec app python -m etl.load_prices --period 5y
```

3. Интерфейс: http://localhost:8501

> В PowerShell нет оператора `<`, поэтому SQL-файлы передаются через `Get-Content ... |`.

### Способ B: локальные Python и PostgreSQL

Локальный unix-сокет и peer-аутентификация в Windows недоступны, поэтому параметры
подключения задаются явно.

1. Установите [Python 3.10+](https://www.python.org/downloads/) (отметьте
   *Add python.exe to PATH*) и [PostgreSQL 14+](https://www.postgresql.org/download/windows/).
   Запомните пароль пользователя `postgres`, заданный при установке.
   Если команда `python` выводит только слово `Python` или открывает Microsoft Store,
   отключите «Псевдонимы выполнения приложений» для `python.exe` в
   Параметры → Приложения → Дополнительные параметры приложений, либо используйте `py`.
2. Создайте базу и примените SQL (путь к `psql` может отличаться):

```powershell
$env:PGPASSWORD="ваш_пароль"
psql -U postgres -h localhost -c "CREATE DATABASE stock_prediction;"
psql -U postgres -h localhost -d stock_prediction -f sql/schema.sql
psql -U postgres -h localhost -d stock_prediction -f sql/seed_tickers.sql
```

3. Создайте окружение и установите зависимости:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Если активация блокируется политикой безопасности:
`Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`.

4. Задайте параметры БД, загрузите данные и запустите интерфейс:

```powershell
$env:DB_NAME="stock_prediction"
$env:DB_HOST="localhost"; $env:DB_USER="postgres"; $env:DB_PASSWORD="ваш_пароль"
python -m etl.load_prices --period 5y
python -m streamlit run app.py
```

При первом запуске Streamlit попросит e-mail — оставьте поле пустым и нажмите Enter.
Переменные `$env:` действуют только в текущем окне PowerShell и должны быть заданы
в каждом новом окне. Если в начале строки нет `(.venv)`, окружение нужно активировать заново.

## Решение проблем (Windows)

| Симптом | Причина | Решение |
|---|---|---|
| `streamlit` не распознаётся | `Scripts` нет в `PATH` / окружение не активно | `python -m streamlit run app.py` |
| `python` печатает только `Python` | Заглушка Microsoft Store | Отключить псевдоним или использовать `py` |
| `ParserError ... оператор "<"` | PowerShell не поддерживает `<` | `Get-Content файл.sql \| ...` |
| `docker` не распознаётся | Окно открыто до установки Docker | Открыть новый PowerShell |
| `failed to connect to the docker API ... docker_engine` | Docker Desktop не запущен | Запустить Docker Desktop, дождаться *Engine running* |
| `no configuration file provided: not found` | Команда запущена не из папки проекта | `cd` в корень проекта |
| `psycopg2 ... Connection refused` (порт 5432) | PostgreSQL не запущен | Запустить БД (`docker compose up -d` или служба PostgreSQL) |
| `No module named pandas / streamlit` | Не активировано `.venv` | `.\.venv\Scripts\Activate.ps1`, затем `pip install -r requirements.txt` |
| `Yahoo Finance не вернул данных`, `curl: (28)` / `SSLError` | Yahoo недоступен из сети | VPN в режиме TUN (для Docker/WSL 2 системного прокси недостаточно) или прокси с Allow LAN |
| `curl: (7) ... over proxy host.docker.internal` | Прокси на указанном порту не запущен | Указать реальный порт или запускать без прокси |

Проверка доступа к Yahoo из контейнера:

```powershell
docker compose exec app python -c "import urllib.request; print(urllib.request.urlopen('https://query1.finance.yahoo.com', timeout=10).status)"
```

Загрузка через прокси (подставьте свой порт):

```powershell
docker compose exec -e HTTPS_PROXY=http://host.docker.internal:7890 -e HTTP_PROXY=http://host.docker.internal:7890 app python -m etl.load_prices --period 5y
```

## Docker (macOS / Linux)

```bash
docker compose up --build -d
docker compose exec -T db psql -U stock -d stock_prediction < sql/schema.sql
docker compose exec -T db psql -U stock -d stock_prediction < sql/seed_tickers.sql
docker compose exec app python -m etl.load_prices --period 5y
# интерфейс: http://localhost:8501
```

## Конфигурация БД

Приоритет источников (см. `etl/db.py`):

1. `DATABASE_URL` — строка подключения целиком;
2. `DB_NAME`, `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`;
3. по умолчанию — локальный сокет и текущий пользователь ОС.

Пример — в `.env.example`. В Docker используется пользователь `stock`,
при локальной установке — `postgres` (или ваш).

## Что делает программа

1. **ETL (`etl/load_prices.py`)** — качает историю с Yahoo Finance и пишет в
   `historical_prices`. Повторный запуск не создаёт дублей: `ON CONFLICT
   (ticker_id, trade_date) DO UPDATE`. Цены берутся скорректированными на сплиты
   и дивиденды (`auto_adjust=True`). Ошибка по одному тикеру не роняет весь запуск.
   Попутно удаляются «зависшие» даты, которых нет в свежих данных (см.
   [«Качество данных»](#качество-данных-и-защита-от-пиков)).
2. **Прогноз (`etl/predict.py`)** — читает `close` за последние ~2 года, обучает
   модель и пишет результат в `predictions` через upsert
   `(ticker_id, model_name, target_date)`. Горизонт задаётся в **торговых** днях,
   выходные и праздники NYSE пропускаются. Считается бэктест (MAE / RMSE / MAPE)
   и сравнение с наивным прогнозом.
3. **Интерфейс (`app.py`)** — выбор тикера и модели, горизонт, график истории и
   прогноза, метрики качества, таблица последних прогнозов из БД.

Модели: `arima` — ARIMA(2, 1, 2) на уровнях цены; `naive` — «последняя известная
цена» (бейзлайн для сравнения).

```bash
python -m etl.predict --symbol AAPL --days 14 --model arima
python -m etl.predict --symbol AAPL --days 30 --model naive
```

## Схема БД

Три таблицы со связями (внешние ключи, `ON DELETE CASCADE`) и view
`latest_predictions` — последний прогноз по каждому тикеру и модели.

```mermaid
erDiagram
    TICKERS ||--o{ HISTORICAL_PRICES : "has"
    TICKERS ||--o{ PREDICTIONS : "has"

    TICKERS {
        int id PK
        varchar symbol
        varchar company_name
        varchar sector
        timestamp created_at
    }

    HISTORICAL_PRICES {
        bigint id PK
        int ticker_id FK
        date trade_date
        numeric open
        numeric high
        numeric low
        numeric close
        bigint volume
    }

    PREDICTIONS {
        bigint id PK
        int ticker_id FK
        timestamp prediction_date
        date target_date
        numeric predicted_price
        varchar model_name
    }
```

Ключевые ограничения:

* `historical_prices`: `UNIQUE (ticker_id, trade_date)` — идемпотентный ETL;
* `predictions`: `UNIQUE (ticker_id, model_name, target_date)` — пересчёт
  обновляет прогноз, а не копит дубли.

`schema.sql` идемпотентен: его можно применять повторно к существующей базе
(он сам уберёт устаревшие индексы/колонки и дубли).

## Качество данных и защита от «пиков»

Исторические котировки — внешние данные, и они не всегда идеальны. В проекте
учтены три типичные проблемы.

### 1. Повторная загрузка не создаёт дублей

Вставка идёт через `INSERT ... ON CONFLICT (ticker_id, trade_date) DO UPDATE`,
поэтому повторный запуск ETL обновляет существующие строки, а не накапливает
копии.

### 2. Праздники и разовые закрытия бирж

Горизонт прогноза считается в торговых днях: выходные и праздники NYSE
отбрасываются. Но помимо «календарных» праздников бывают разовые закрытия.
Пример из этой базы: **9 января 2025 года** биржи США были закрыты
(национальный траур по Джимми Картеру). В стандартном календаре праздников
этой даты нет, Yahoo Finance данных за неё не отдаёт, поэтому в таблице могли
оставаться «зависшие» строки от прошлых загрузок. На графике они выглядели как
нереальные иглы: цена вырастала в десятки раз и на следующий день возвращалась
(например, KO: `58 → 1694 → 58`).

### 3. Самоочистка при загрузке

`upsert_prices` после вставки удаляет строки в загруженном диапазоне дат,
которых нет в свежих данных:

```sql
DELETE FROM historical_prices
WHERE ticker_id = %s
  AND trade_date BETWEEN %s AND %s
  AND trade_date <> ALL(%s);
```

Это автоматически убирает разовые закрытия и праздники вне календаря при
каждом запуске ETL. Дополнительно `load_history` отбрасывает даты, которые не
являются торговыми по календарю NYSE, — на случай, если такие строки уже лежат
в базе.

### Нюанс с источником данных

Yahoo Finance не всегда доступен: возможны сетевые блокировки, таймауты и
ограничение частоты запросов (`HTTP 429 Too Many Requests`). ETL устойчив к
этому: ошибка по одному тикеру не роняет весь запуск (rollback и переход к
следующему), а при недоступности источника данные просто не обновляются — уже
загруженная история остаётся целой. Если Yahoo вернул `429`, подождите несколько
минут и повторите `python -m etl.load_prices --period 5y`.

## Решения по ходу разработки

* **Дубли при повторной загрузке** — решены через `ON CONFLICT (ticker_id,
  trade_date)`.
* **`No supported index` в statsmodels** — из-за «рваного» DatetimeIndex
  (выходные и праздники). Индекс сбрасывается перед обучением, а будущие даты
  генерируются отдельно по календарю NYSE.
* **`TypeError` при вычитании `Decimal` и `float`** — значения из БД явно
  приводятся к `float`.
* **Пропадающий прогноз в Streamlit** — каждый rerun перезапускает скрипт,
  поэтому результат хранится в `st.session_state`.
* **Одно соединение на всё приложение** — psycopg2 не потокобезопасен, а после
  ошибки транзакция остаётся в состоянии `aborted`. Теперь соединение
  открывается на запрос.
* **«Иглы» на графике из разовых закрытий бирж** — в таблице оставались строки
  за 2025-01-09 (дата вне стандартного календаря праздников). Добавлена
  самоочистка в ETL и фильтр торговых дней в `load_history`.
* **Плоский прогноз ARIMA** — при `d=1` модель без дрейфа предсказывает нулевые
  разности и сходится к последней цене. Включён `trend="t"` (дрейф) и
  доверительные интервалы через `get_forecast().conf_int()`.

## Ограничения

* ARIMA(2,1,2) на уровнях цены — учебная модель; на длинном горизонте прогноз
  близок к случайному блужданию.
* **Доверительный интервал выглядит широким** — это честная волатильность:
  ~1.3% в день даёт примерно ±10% за 14 торговых дней. Логарифмические
  доходности и другие порядки ARIMA дают не более узкую, а более широкую
  полосу, поэтому искусственно её не сужаем.
* **ARIMA на дневных ценах близка к наивному прогнозу** — на случайном
  блуждании предсказуемого преимущества почти нет; модель полезна как учебная
  демонстрация, а не как торговый сигнал.
* **Yahoo Finance не всегда отдаёт данные** — возможны сетевые блокировки,
  таймауты и `HTTP 429`. Повторный запуск ETL безопасен и не портит уже
  загруженную историю (см. «Качество данных»).
* Праздники NYSE учтены, но календарь зашит в код — при смене биржи его нужно
  заменить.
* Нет авторизации и истории версий прогнозов: на каждую пару
  (тикер, модель, дата) хранится только последний расчёт.
