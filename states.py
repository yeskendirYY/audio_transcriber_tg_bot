from aiogram.fsm.state import State, StatesGroup


class TicketStates(StatesGroup):
    waiting_audio_create = State()   # Ожидаем аудио для создания заявки
    waiting_audio_close = State()    # Ожидаем аудио для закрытия заявки

