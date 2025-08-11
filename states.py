from aiogram.fsm.state import StatesGroup, State


class DateSelection(StatesGroup):
    start_date = State()
    end_date = State()


class AdminState(StatesGroup):
    admin = State()
    newsletter = State()
