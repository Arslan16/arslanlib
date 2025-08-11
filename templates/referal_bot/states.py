from aiogram.fsm.state import StatesGroup, State

class MoneyOutputState(StatesGroup):
    choose_money_output_type = State()
    get_payments = State()
