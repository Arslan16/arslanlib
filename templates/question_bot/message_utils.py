from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from ...custom_logger import *
from .database_utils import *
from .states import *
from ...message_utils import send_message_to_admin


async def handle_question(v_in_source: Message | CallbackQuery, v_in_state: FSMContext, v_in_question: str, v_in_i_order_number: int):
    await v_in_state.set_state(QuestionState.custom_answer)
    await v_in_state.update_data(s_question=v_in_question, i_order_number=v_in_i_order_number)
    logger.debug(f"{v_in_question=} {v_in_i_order_number=}")
    await bot.send_message(v_in_source.from_user.id, v_in_question, save_message=False)
    await send_message_to_admin(f"Отправлен вопрос: {v_in_question}", v_in_source)
    await write_log_info(f"Отправлен вопрос", {log_i_user_id: v_in_source.from_user.id, user: standart_user_arguments(v_in_source), "s_question": v_in_question})


async def start_asking_questions(v_in_source: Message | CallbackQuery, v_in_state: FSMContext, v_in_session: AsyncSession):
    first_question = await get_question(v_in_source.from_user.id, 1, v_in_session)
    if isinstance(first_question, str):
        await handle_question(v_in_source, v_in_state, first_question, 1)
        await write_log_info("Начат цикл по отправке вопросов!", {log_i_user_id: v_in_source.from_user.id, user: standart_user_arguments(v_in_source)})
