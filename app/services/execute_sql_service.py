from sqlalchemy import text
from app.connections.db_connection import get_async_db_session
from app.loggers.service_logger import service_logger


async def execute_sql(sql_query: str) -> int:
    """Выполняет SQL запрос и возвращает одно число"""
    
    service_logger.info("Выполнение SQL-запроса: %s", sql_query)
    
    async with get_async_db_session() as session:
        try:
            result = await session.execute(text(sql_query))
            value = result.scalar()
            service_logger.info("SQL РЕЗУЛЬТАТ: %s", value)
            return int(value) if value is not None else 0
        except Exception as e:
            
            service_logger.exception("SQL ОШИБКА: %s", e)
            raise