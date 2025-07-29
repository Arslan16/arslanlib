from aiogram.fsm.state import StatesGroup, State

class QuestionState(StatesGroup):
    custom_answer = State()
    finish = State()
