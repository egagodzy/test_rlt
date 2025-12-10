from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from aiogram.filters import Command

from app.services.llm_service import text_to_sql
from app.services.execute_sql_service import execute_sql

from app.settings.bot_settings import bot_settings

from app.loggers.bot_logger import bot_logger


bot = Bot(token=bot_settings.BOT_TOKEN)
dp = Dispatcher()


@dp.message(Command('start'))
async def cmd_start(message: Message):
    bot_logger.info(f"Нажатие кнопки start пользователем: {message.from_user.id}")
    
    await message.answer(
        "Привет! Я бот для аналитики по видео.\n"
        "Задавай вопросы на русском языке\n"
        "Например:\n"
        "• Сколько всего видео в системе?\n"
        "• Сколько видео набрало больше 100000 просмотров?"
    )

@dp.message(F.text)
async def handle_query(message: Message):
    try:
        
        await message.bot.send_chat_action(message.chat.id, "typing")
        
        # 1. Преобразуем текст в SQL
        sql_query = await text_to_sql(message.text)
        bot_logger.info(f"Сгенерированный SQL: {sql_query}")
        
        # 2. Выполняем SQL
        result = await execute_sql(sql_query)
        
        # 3. Отправляем результат
        await message.answer(str(result))
        
    except Exception as e:
        bot_logger.error(f"Ошибка: {e}")
        await message.answer("Произошла ошибка при обработке запроса")


async def on_startup() -> None:
    bot_logger.info("✅ Бот запускается...")


async def on_shutdown() -> None:
    bot_logger.info("🛑 Бот останавливается...")


async def start_bot():
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    bot_logger.info("▶️ Запуск long polling")
    await dp.start_polling(bot)
    bot_logger.info("⏹ Остановка long polling")
