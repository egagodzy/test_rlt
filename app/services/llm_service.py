from openai import AsyncOpenAI
from app.settings.bot_settings import bot_settings
from app.loggers.service_logger import service_logger


client = AsyncOpenAI(
    api_key=bot_settings.PERPLEXITY_API_KEY, base_url="https://api.perplexity.ai"
)

SYSTEM_PROMPT = """Ты — эксперт по SQL для PostgreSQL. Преобразуй запрос пользователя в SQL-запрос.

СХЕМА БАЗЫ ДАННЫХ:

Таблица: videos
- id (bigint, PK) - идентификатор видео
- creator_id (integer) - идентификатор креатора
- video_created_at (timestamp) - дата публикации видео
- views_count (integer) - финальное количество просмотров
- likes_count (integer) - финальное количество лайков
- comments_count (integer) - финальное количество комментариев
- reports_count (integer) - финальное количество жалоб

Таблица: video_snapshots
- id (bigint, PK)
- video_id (bigint, FK → videos.id)
- views_count (integer) - текущие просмотры на момент замера
- likes_count (integer)
- comments_count (integer)
- reports_count (integer)
- delta_views_count (integer) - прирост просмотров с прошлого замера
- delta_likes_count (integer)
- delta_comments_count (integer)
- delta_reports_count (integer)
- created_at (timestamp) - время замера (раз в час)

ПРАВИЛА:
1. Возвращай ТОЛЬКО SQL-запрос, без объяснений, markdown или лишнего текста
2. Используй SELECT с агрегатными функциями (COUNT, SUM)
3. Для дат используй DATE(created_at) = 'YYYY-MM-DD'
4. Результат должен быть одним числом
5. Используй video_snapshots для подсчета приростов (delta_*)
6. Используй videos для итоговой статистики
7. COALESCE для безопасности с NULL

ПРИМЕРЫ:

Вопрос: "Сколько всего видео есть в системе?"
SQL: SELECT COUNT(*) FROM videos;

Вопрос: "Сколько видео у креатора с id 123 вышло с 1 ноября 2025 по 5 ноября 2025 включительно?"
SQL: SELECT COUNT(*) FROM videos WHERE creator_id = 123 AND video_created_at >= '2025-11-01' AND video_created_at < '2025-11-06';

Вопрос: "Сколько видео набрало больше 100000 просмотров за всё время?"
SQL: SELECT COUNT(*) FROM videos WHERE views_count > 100000;

Вопрос: "На сколько просмотров в сумме выросли все видео 28 ноября 2025?"
SQL: SELECT COALESCE(SUM(delta_views_count), 0) FROM video_snapshots WHERE DATE(created_at) = '2025-11-28';

Вопрос: "Сколько разных видео получали новые просмотры 27 ноября 2025?"
SQL: SELECT COUNT(DISTINCT video_id) FROM video_snapshots WHERE delta_views_count > 0 AND DATE(created_at) = '2025-11-27';

Вопрос пользователя:
"""


async def text_to_sql(user_query: str) -> str:
    """Преобразует запрос на естественном языке в SQL"""
    
    service_logger.info("Запрос от пользователя для LLM: %s", user_query)
    
    try:
        response = await client.chat.completions.create(
            model="sonar",  # или "sonar-pro" для более сложных запросов
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_query},
            ],
            temperature=0.1,  # низкая температура для детерминированности
            max_tokens=200,
        )

        sql_query = response.choices[0].message.content.strip()

        # Удаляем markdown форматирование если есть
        sql_query = sql_query.replace("``````", "").strip()

        service_logger.info("Сгенерированный SQL-запрос: %s", sql_query)
        
        # Валидация: запрос должен начинаться с SELECT
        if not sql_query.upper().startswith("SELECT"):
            service_logger.error("LLM вернула некорректный SQL (нет SELECT): %s", sql_query)
            raise ValueError("Запрос должен начинаться с SELECT")

        return sql_query

    except Exception as e:
        service_logger.exception("Ошибка при генерации SQL через LLM: %s", e)
        raise Exception(f"Ошибка при генерации SQL: {str(e)}")
