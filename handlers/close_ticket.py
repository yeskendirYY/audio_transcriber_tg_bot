from aiogram import types, Router, Bot
from aiogram.enums import ContentType
from aiogram.fsm.context import FSMContext

from states import TicketStates
from services.stt import transcribe_audio
from services.dify import postprocess_text
from database import get_open_tickets, close_ticket

import os

router = Router()


@router.message(lambda message: message.text == "✅ Закрыть заявку")
async def handle_close_ticket(message: types.Message):
    user_id = message.from_user.id
    tickets = await get_open_tickets(user_id)

    if not tickets:
        await message.answer("У вас нет открытых заявок.")
        return

    # Формируем список с InlineKeyboard кнопками
    text = "Выберите заявку для закрытия:\n\n"

    buttons = []
    for ticket in tickets:
        number = f"TG-{ticket['id']:05d}"
        text += f"📋 {number} | 🔧 {ticket['type_name']}\n"
        buttons.append([
            types.InlineKeyboardButton(
                text=f"{number} — {ticket['type_name'][:30]}",
                callback_data=f"close:{ticket['id']}",
            )
        ])

    keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer(text, reply_markup=keyboard)


@router.callback_query(lambda callback: callback.data.startswith("close:"))
async def handle_select_ticket_to_close(callback: types.CallbackQuery, state: FSMContext):
    ticket_id = int(callback.data.split(":")[1])

    # Сохраняем ID заявки в FSM-хранилище
    await state.update_data(closing_ticket_id=ticket_id)
    await state.set_state(TicketStates.waiting_audio_close)

    number = f"TG-{ticket_id:05d}"

    await callback.message.answer(
        f"🎤 Отправьте голосовое сообщение с комментарием "
        f"по закрытию заявки {number}.\n\n"
        f"Расскажите: что было сделано, какой результат, "
        f"есть ли дополнительные замечания.\n\n"
        f"Для отмены нажмите /cancel"
    )
    await callback.answer()


@router.message(TicketStates.waiting_audio_close, lambda message: message.content_type in [
    ContentType.VOICE,
    ContentType.AUDIO,
    ContentType.DOCUMENT,
    ContentType.VIDEO_NOTE,
])
async def handle_audio_close(message: types.Message, state: FSMContext, bot: Bot):
    # Определяем файл
    if message.voice:
        file_id = message.voice.file_id
        file_name = "voice.ogg"
    elif message.audio:
        file_id = message.audio.file_id
        file_name = message.audio.file_name or "audio.mp3"
    elif message.video_note:
        file_id = message.video_note.file_id
        file_name = "video_note.mp4"
    elif message.document:
        file_id = message.document.file_id
        file_name = message.document.file_name or "document"
    else:
        await message.answer("Не могу распознать файл.")
        return

    # Уникальное имя файла
    file_name = f"{message.from_user.id}_{message.message_id}_{file_name}"
    file_path = f"./downloads/{file_name}"

    await message.answer("⏳ Обрабатываю запись...")

    # Скачиваем файл
    file = await bot.get_file(file_id)
    await bot.download_file(file.file_path, file_path)

    # STT — получаем текст
    text = await transcribe_audio(file_path)

    if not text:
        await state.clear()
        await message.answer("Не удалось распознать речь. Попробуйте ещё раз.")
        return
    
    text = await postprocess_text(text, message.from_user.id)

    # Достаём ID заявки из FSM-хранилища
    data = await state.get_data()
    ticket_id = data["closing_ticket_id"]

    # Закрываем заявку в БД
    ticket = await close_ticket(ticket_id, text)

    # Формируем карточку
    number = f"TG-{ticket['id']:05d}"
    response_text = (
        "═══════════════════════════\n"
        "✅ ЗАЯВКА ЗАКРЫТА\n\n"
        f"📋 Номер заявки: {number}\n"
        f"🔧 Тип задачи: {ticket['type_name']}\n"
        f"📝 Описание проблемы:\n{ticket['description']}\n\n"
        f"👤 Ответственный: {ticket['responsible']}\n"
        f"📅 Дата создания: {ticket['created_at']}\n"
        f"🟢 Статус: {ticket['status']}\n"
        f"📅 Дата закрытия: {ticket['closed_at']}\n"
        f"💬 Комментарий:\n{text}\n"
        "═══════════════════════════"
    )

    await state.clear()
    await message.answer(response_text)


@router.message(TicketStates.waiting_audio_close)
async def handle_not_audio_close(message: types.Message):
    await message.answer(
        "Пожалуйста, отправьте голосовое сообщение или аудиофайл.\n"
        "Для отмены нажмите /cancel"
    )