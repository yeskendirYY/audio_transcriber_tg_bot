from aiogram import types, Router
from aiogram.filters import CommandStart, Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext

router = Router()

# Создаём клавиатуру главного меню
main_menu_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📝 Открыть заявку")],
        [KeyboardButton(text="📋 Все заявки"), KeyboardButton(text="✅ Закрыть заявку")],
    ],
    resize_keyboard=True,
)

@router.message(CommandStart())
async def handle_start(message: types.message, state: FSMContext):
    await state.clear()
    await message.answer(
        """
        Я ваш пилотный голосовой помощник для ведения учета задач BI Service. Реализовано командой shai.pro.

        Я могу завести новую заявку, показать весь список и закрыть открытую заявку Выбери действие:
        """,
        reply_markup=main_menu_keyboard,
    )

@router.message(Command("cancel"))
async def handle_cancel(message: types.message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Действие отменено. Выберите действие:",
        reply_markup=main_menu_keyboard,
    )