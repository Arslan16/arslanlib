from aiogram.types import Message

from ...init_settings import ProjectSettings
from ...custom_logger import (
    user,
    log_i_user_id,
    standart_user_arguments,
    write_log_error,
    write_log_info,
)
from ...message_utils import send_message_to_admin
from .utils import ask, NEURO_MODELS


async def gpt_bot_handle_user_message(
    message: Message
):
    try:
        msg = await ProjectSettings.bot.send_message(message.from_user.id, "Ваш запрос обрабатывается")
        await send_message_to_admin(f"Задал вопрос: {message.text}", message)
        await write_log_info(
            "Задал вопрос",
            {
                log_i_user_id: message.from_user.id,
                user: standart_user_arguments(message),
                "question": message.text
            }
        )
        response = await ask(message.text, NEURO_MODELS.g4f)
        await ProjectSettings.bot.delete_message(message.from_user.id, msg.message_id)
        await ProjectSettings.bot.send_message(message.from_user.id, str(response), parse_mode="Markdown")
    except Exception as exc:
        await write_log_error(
            exc,
            {
                log_i_user_id: message.from_user.id,
                user: standart_user_arguments(message)
            }
        )
