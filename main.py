import asyncio
import os

from aiogram import Bot, Dispatcher
from dotenv import load_dotenv

from database import init_db
from handlers import start, create_ticket, list_tickets, close_ticket

load_dotenv()
os.makedirs("./downloads", exist_ok=True)

bot = Bot(token=os.getenv("BOT_TOKEN"))
dp = Dispatcher()

# Подключаем роутеры
dp.include_router(start.router)
dp.include_router(create_ticket.router)
dp.include_router(list_tickets.router)
dp.include_router(close_ticket.router)


async def main():
    await init_db()
    print("Бот запущен!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())