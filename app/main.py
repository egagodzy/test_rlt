from asyncio import run
from app.core.bot import start_bot
from app.services.loader_video_data_to_db_service import load_data_from_json


async def initialize_and_start() -> None:
    """Инициализация и запуск бота"""
    
    await load_data_from_json("videos.json")
    
    await start_bot()

def start() -> None:
    """Entry point для запуска"""

    run(initialize_and_start())
