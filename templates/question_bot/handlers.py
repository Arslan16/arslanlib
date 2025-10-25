from aiogram import F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from ...utils import private_chat
from ...custom_logger import (
    user,
    standart_user_arguments,
    write_log_info
)
from ...message_utils import send_message_to_admin
from .states import QuestionState
from .database_utils import save_to_t_answers, get_question
from .message_utils import handle_question
from .custom_router import CustomQuestionRouter


question_rt = CustomQuestionRouter()


@question_rt.message(private_chat, QuestionState.custom_answer, F.text)
async def custom_answer_handler(
    message: Message,
    state: FSMContext,
    session: AsyncSession
):
    dict_data = await state.get_data()
    s_question, i_order_number = dict_data.get("s_question"), dict_data.get("i_order_number")
    await save_to_t_answers(message.from_user.id, s_question, message.text, session)
    if isinstance(dict_answers := dict_data.get("dict_answers"), dict):
        dict_answers[s_question] = message.text
    else:
        dict_answers = {s_question : message.text}
    await state.update_data(dict_answers=dict_answers)
    await send_message_to_admin(f"Ответил на вопрос:\n\n{message.text}", message)
    await write_log_info(
        "Ответил на вопрос:",
        {
            user: standart_user_arguments(message),
            "answer": message.text
        }
    )
    question = await get_question(message.from_user.id, i_order_number + 1, session)
    if isinstance(question, str):
        # Продолжаем задавать вопросы пока они не кончатся
        await handle_question(message, state, question, i_order_number + 1)
    # Если вопросы кончились то бот вызывает обработчик этого события
    # finish_question_handler - то что бот должен сделать по завершению вопросов. Поблагодарить, спросить номер и тд
    elif callable(question_rt.finish_question_handler):
        await state.set_state(QuestionState.finish)
        await question_rt.finish_question_handler(message, state, session)
    else:
        raise TypeError(
                "Обработчик finish_question_handler должен быть функцией !"
                "Используйте question_rt.finish_question_handler = your_function_to_finish_asking"
        )
