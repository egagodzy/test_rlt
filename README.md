# Video Analytics Telegram Bot

Telegram-бот для аналитики по видео, который принимает запросы на естественном русском языке, преобразует их в SQL и возвращает одно числовое значение (count/sum/прирост).

---

## Запуск проекта

#### Предварительные требования

- Docker / Docker Compose
- Telegram Bot Token
- API-ключ Perplexity (Sonar)

#### 1. Создать `.env` в корне проекта

PostgreSQL
    - POSTGRES_USER=user_name_here
    - POSTGRES_PASSWORD=secure_password_here
    - POSTGRES_HOST=localhost
    - POSTGRES_PORT=5432
    - POSTGRES_DB=video_analytics

Telegram bot
    - BOT_TOKEN=your_telegram_bot_token_here

Perplexity
    - PERPLEXITY_API_KEY=your_perplexity_api_key_here


#### 2. Запустить PostgreSQL и бота

docker compose up --build -d

    - Сервис `postgres` поднимает БД PostgreSQL 16
    - Сервис `bot` собирает образ проекта, ставит зависимости через `uv`, загружает данные и запускает Telegram-бота

Посмотреть логи бота:

    - docker compose logs -f bot


Остановить:

    - docker compose down

Перед запуском бота проводится применение миграций, а так же запись данных из `videos.json`

---


## Как задать токен Telegram-бота

Токен задаётся через переменную окружения `BOT_TOKEN`.

BOT_TOKEN=your_telegram_bot_token_here


В коде используется Pydantic Settings (`BotSettings`), который читает значение `BOT_TOKEN` из окружения и пробрасывает его в `Bot(token=...)`.

---

## Архитектура и подход

### Общая структура

- `app/core/bot.py` — конфигурация aiogram, хендлеры `/start` и текстовых сообщений, запуск polling
- `app/models/v1.py` — SQLAlchemy-модели:
    - `Video` — итоговая статистика по видео
    - `VideoSnapshot` — почасовые снапшоты
- `app/connections/db_connection.py` — создание `AsyncEngine`, `async_sessionmaker`, выдача `AsyncSession`
- `app/services/loader_video_data_to_db_service.py` — асинхронная загрузка JSON в PostgreSQL
- `app/services/llm_service.py` — преобразование текста в SQL через LLM
- `app/services/execute_sql_service.py` — выполнение сгенерированного SQL-запроса
- `app/settings/*.py` — конфигурация через Pydantic Settings (БД, бот, LLM)
- `app/loggers/*` — настройка логирования (бот, сервисы)

### Модели данных

**Таблица `videos`**

- `id: UUID` — идентификатор видео
- `creator_id: UUID` — идентификатор креатора
- `video_created_at: datetime` — дата и время публикации
- `views_count, likes_count, comments_count, reports_count: int` — финальные метрики
- `created_at, updated_at: datetime` — служебные поля
- `snapshots: relationship[list[VideoSnapshot]]` — связь один-ко-многим

**Таблица `video_snapshots`**

- `id: UUID`
- `video_id: UUID` (FK → `videos.id`)
- текущие значения: `views_count`, `likes_count`, `comments_count`, `reports_count`
- дельты: `delta_views_count`, `delta_likes_count`, `delta_comments_count`, `delta_reports_count`
- `created_at, updated_at: datetime`

Все `datetime` приводятся к naive UTC при загрузке, в БД хранятся как `TIMESTAMP WITHOUT TIME ZONE`.

### Миграции

Для миграций используется `alembic`.
Все данные лежат в migrations перед запуском применяются.

---

## Преобразование текстовых запросов в SQL

### Поток запроса

1. Пользователь пишет в Telegram боту фразу на русском.
2. Хендлер `handle_query` принимает текст и передаёт его в `text_to_sql(...)`.
3. `text_to_sql(...)` отправляет запрос в LLM с подробным system prompt и схемой БД.
4. LLM возвращает строку с SQL-запросом (только `SELECT`).
5. Функция `execute_sql(...)` выполняет запрос в PostgreSQL и возвращает одно число.
6. Бот отправляет это число пользователю.

---

## Использование LLM (Perplexity Sonar)

### Клиент

Используется совместимый с OpenAI клиент:

from openai import AsyncOpenAI
from app.settings.bot_settings import bot_settings

client = AsyncOpenAI(
    api_key=bot_settings.PERPLEXITY_API_KEY,
    base_url="https://api.perplexity.ai",
)

### Описание схемы и промпт

Модели передаётся подробный `system - prompt` с описанием схемы БД и правилами генерации:

- Описание таблиц `videos` и `video_snapshots` с полями и типами.
- Указания:
    1. Возвращать **только** SQL (без Markdown и пояснений).
    2. Использовать только `SELECT` с агрегатами `COUNT`, `SUM` и т.п.
    3. Для дат использовать `DATE(created_at) = 'YYYY-MM-DD'` или `BETWEEN` по `video_created_at`.
    4. Итоговые метрики считать из `videos`.
    5. Приросты считать по `delta_*` из `video_snapshots`.
    6. Оборачивать суммы в `COALESCE(..., 0)` для защиты от `NULL`.
- Примеры (few-shot):
    - «Сколько всего видео есть в системе?» → `SELECT COUNT(*) FROM videos;`
    - «Сколько видео у креатора с id 2dade264da8a4bf4bd9cf3bd025678e7 вышло с 1 ноября 2025 по 5 ноября 2025 включительно?»  
        → `SELECT COUNT(*) FROM videos WHERE creator_id = 2dade264da8a4bf4bd9cf3bd025678e7 AND video_created_at >= '2025-11-01' AND video_created_at < '2025-11-06';`
    - «На сколько просмотров в сумме выросли все видео 28 ноября 2025?»  
        → `SELECT COALESCE(SUM(delta_views_count), 0) FROM video_snapshots WHERE DATE(created_at) = '2025-11-28';`
    - «Сколько разных видео получали новые просмотры 27 ноября 2025?»  
        → `SELECT COUNT(DISTINCT video_id) FROM video_snapshots WHERE delta_views_count > 0 AND DATE(created_at) = '2025-11-27';`

### Валидация SQL

После ответа модели:

- обрезаются возможные `````` оболочки,
- проверяется, что строка начинается с `SELECT`,
- при нарушении правил выбрасывается ошибка.

---

## Пример диалога с ботом

- Пользователь: `Сколько видео у креатора с id 2dade264da8a4bf4bd9cf3bd025678e7 вышло с 1 ноября 2025 по 5 ноября 2025 включительно?`  
- Бот: `3`

- Пользователь: `Сколько разных видео получали новые просмотры 27 ноября 2025?`  
- Бот: `226`

Бот всегда отвечает одним числом, без дополнительных комментариев — это важно для автоматической проверки.