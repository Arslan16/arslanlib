from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from ...init_settings import ProjectSettings
from ...custom_logger import (
    log_i_user_id,
    logger,
    user,
    write_log_info,
    standart_user_arguments
)
from ...message_utils import send_message_to_admin
from .states import QuestionState
from .database_utils import get_question


async def handle_question(
    v_in_source: Message | CallbackQuery,
    v_in_state: FSMContext,
    v_in_question: str,
    v_in_i_order_number: int
):
    await v_in_state.set_state(QuestionState.custom_answer)
    await v_in_state.update_data(s_question=v_in_question, i_order_number=v_in_i_order_number)
    logger.debug(f"{v_in_question=} {v_in_i_order_number=}")
    await ProjectSettings.bot.send_message(
        chat_id=v_in_source.from_user.id,
        text=v_in_question,
        save_message=False
    )
    await send_message_to_admin(f"Отправлен вопрос: {v_in_question}", v_in_source)
    await write_log_info(
        "Отправлен вопрос",
        {
            log_i_user_id: v_in_source.from_user.id,
            user: standart_user_arguments(v_in_source),
            "s_question": v_in_question
        }
    )


async def start_asking_questions(
    v_in_source: Message | CallbackQuery,
    v_in_state: FSMContext,
    v_in_session: AsyncSession
):
    first_question = await get_question(v_in_source.from_user.id, 1, v_in_session)
    if isinstance(first_question, str):
        await handle_question(v_in_source, v_in_state, first_question, 1)
        await write_log_info(
            "Начат цикл по отправке вопросов!",
            {
                log_i_user_id: v_in_source.from_user.id,
                user: standart_user_arguments(v_in_source)
            }
        )
