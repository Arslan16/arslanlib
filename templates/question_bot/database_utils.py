from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...custom_logger import (
    log_i_user_id,
    write_log_error,
    write_log_info,
    successful_save
)
from ...model_registry import models_registrator


async def get_question(
    v_in_i_user_id: int,
    v_in_i_question_number: int,
    v_in_session: AsyncSession
) -> str | None:
    try:
        stmt = select(
            models_registrator.t_questions.s_text
        ).where(
            models_registrator.t_questions.i_order_number == v_in_i_question_number
        )
        result = await v_in_session.scalar(stmt)
        if isinstance(result, str):
            return result.replace("\\n", "\n")
        return None
    except Exception as exc:
        await write_log_error(
            exc,
            {
                log_i_user_id: v_in_i_user_id,
                "i_question_number": v_in_i_question_number
            }
        )
        return None


async def save_to_t_answers(
    v_in_i_user_id: int,
    v_in_s_question: str,
    v_in_s_answer: str,
    v_in_session: AsyncSession
):
    try:
        incoming_answer = models_registrator.t_answers(
            i_user_id=v_in_i_user_id,
            s_question=v_in_s_question,
            s_answer=v_in_s_answer
        )
        v_in_session.add(incoming_answer)
        await v_in_session.commit()
        await write_log_info(
            successful_save(models_registrator.t_answers),
            {
                log_i_user_id: v_in_i_user_id,
                "s_question": v_in_s_question,
                "s_answer": v_in_s_answer
            }
        )
    except Exception as exc:
        await write_log_error(
            exc, {
                log_i_user_id: v_in_i_user_id,
                "s_question": v_in_s_question,
                "s_answer": v_in_s_answer
            }
        )
