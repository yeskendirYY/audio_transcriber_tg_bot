from aiogram import types, Router
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from database import get_tickets, count_tickets

import math

router = Router()

TICKETS_PER_PAGE = 5

def format_ticket_card(ticket: dict) -> str:
    """Форматирует компактную карточку заявки."""
    status_emoji = "🔴" if ticket["status"] == "Новая" else "🟢"
    number = f"TG-{ticket['id']:05d}"

    # Обрезаем описание до 50 символов
    description = ticket["description"]
    if len(description) > 50:
        description = description[:50] + "..."

    return (
        f"▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️\n"
        f"📋 {number} | {status_emoji} {ticket['status']}\n"
        f"🔧 {ticket['type_name']}\n"
        f"📅 {ticket['created_at']}\n"
        f"📝 {description}\n"
        f"▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️"
    )

def get_pagination_keyboard(page: int, total_pages: int) -> InlineKeyboardMarkup:
    """Создаёт кнопки навигации."""
    buttons = []

    if page > 0:
        buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"page:{page - 1}"))

    buttons.append(InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="noop"))

    if page < total_pages - 1:
        buttons.append(InlineKeyboardButton(text="➡️ Далее", callback_data=f"page:{page + 1}"))
    
    return InlineKeyboardMarkup(inline_keyboard=[buttons])

@router.message(lambda message: message.text == "📋 Все заявки")
async def handle_list_tickets(message: types.Message):
    user_id = message.from_user.id
    total = await count_tickets(user_id)

    if total == 0:
        await message.answer('У вас пока нет заявок. Нажмите "📝 Открыть заявку" для создания.')
        return

    total_pages = math.ceil(total / TICKETS_PER_PAGE)
    tickets = await get_tickets(user_id, limit=TICKETS_PER_PAGE, offset=0)

    text = "\n\n".join(format_ticket_card(t) for t in tickets)
    text += f"\n\nСтраница 1 из {total_pages}"

    await message.answer(text, reply_markup=get_pagination_keyboard(0, total_pages))


@router.callback_query(lambda callback: callback.data.startswith("page:"))
async def handle_pagination(callback: types.CallbackQuery):
    page = int(callback.data.split(":")[1])
    user_id = callback.from_user.id

    total = await count_tickets(user_id)
    total_pages = math.ceil(total / TICKETS_PER_PAGE)
    offset = page * TICKETS_PER_PAGE

    tickets = await get_tickets(user_id, limit=TICKETS_PER_PAGE, offset=offset)

    text = "\n\n".join(format_ticket_card(t) for t in tickets)
    text += f"\n\nСтраница {page + 1} из {total_pages}"

    await callback.message.edit_text(text, reply_markup=get_pagination_keyboard(page, total_pages))
    await callback.answer()