from aiogram import types, Router, Bot
from aiogram.enums import ContentType
from aiogram.fsm.context import FSMContext

from states import TicketStates
from services.stt import transcribe_audio
from services.dify import classify_ticket, postprocess_text
from database import create_ticket

import os

router = Router()


@router.message(lambda message: message.text == "📝 Открыть заявку")
async def handle_open_ticket(message: types.Message, state: FSMContext):
    await state.set_state(TicketStates.waiting_audio_create)
    await message.answer(
        "🎤 Отправьте голосовое сообщение с описанием проблемы.\n\n"
        "Расскажите: что случилось, где находится проблема, "
        "какие действия были выполнены.\n\n"
        "Для отмены нажмите /cancel"
    )


@router.message(TicketStates.waiting_audio_create, lambda message: message.content_type in [
    ContentType.VOICE,
    ContentType.AUDIO,
    ContentType.DOCUMENT,
    ContentType.VIDEO_NOTE,
])
async def handle_audio_create(message: types.Message, state: FSMContext, bot: Bot):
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

    # Dify — классификация
    type_name = await classify_ticket(text, message.from_user.id)

    # Сохраняем в БД
    ticket = await create_ticket(
        user_id=message.from_user.id,
        type_name=type_name,
        description=text,
        audio_path=file_path,
    )

    # Формируем карточку
    response_text = (
        "═══════════════════════════\n"
        "✅ ЗАЯВКА СОЗДАНА\n\n"
        f"📋 Номер заявки: {ticket['number']}\n"
        f"🔧 Тип задачи: {ticket['type_name']}\n"
        f"📝 Описание проблемы:\n{ticket['description']}\n\n"
        f"👤 Ответственный: {ticket['responsible']}\n"
        f"📅 Дата создания: {ticket['created_at']}\n"
        f"🔴 Статус: {ticket['status']}\n"
        f"💬 Комментарий: {ticket['comment']}\n"
        "═══════════════════════════"
    )

    # Сбрасываем состояние и отправляем результат
    await state.clear()
    await message.answer(response_text)


@router.message(TicketStates.waiting_audio_create)
async def handle_not_audio_create(message: types.Message):
    await message.answer(
        "Пожалуйста, отправьте голосовое сообщение или аудиофайл.\n"
        "Для отмены нажмите /cancel"
    )