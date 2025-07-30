from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from ...custom_logger import *
from ...message_utils import *
from .utils import ask, NEURO_MODELS


async def gpt_bot_handle_user_message(message: Message, state: FSMContext, session: AsyncSession):
    try:
        msg = await bot.send_message(message.from_user.id, "Ваш запрос обрабатывается")
        await send_message_to_admin(f"Задал вопрос: {message.text}", message)
        await write_log_info(f"Задал вопрос {message.text}", {log_i_user_id: message.from_user.id, user: standart_user_arguments(message)})
        response = await ask(message.text, NEURO_MODELS.g4f)
        await bot.edit_message_text(text=str(response), chat_id=message.from_user.id, parse_mode="Markdown", message_id=msg.message_id)
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: message.from_user.id, user: standart_user_arguments(message)})
