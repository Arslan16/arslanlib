from aiogram.types import CallbackQuery, Message, FSInputFile

from .init_settings import bot
from .custom_logger import *
from .database_utils import *


async def send_message_to_admin(v_in_msg: str, v_in_source: Message | CallbackQuery) -> None:
    try:
        s_txt = f"id:{v_in_source.from_user.id}\n@{v_in_source.from_user.username}\nИмя: {v_in_source.from_user.first_name}\n\n{v_in_msg}"
        for chat in bot.settings.l_admin_ids:
            try:
                await bot.send_message(chat, s_txt, save_message=False)
            except Exception as e:
                await write_log_error(f"Ошибка {e}", {log_i_user_id: chat})
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: v_in_source.from_user.id, "user": standart_user_arguments(v_in_source)})


async def send_excel_to_user(v_in_i_user_id: int, v_in_s_file_path: str):
    # Отправляем документ пользователю
    document = FSInputFile(v_in_s_file_path)
    await bot.send_document(v_in_i_user_id, document)


async def is_user_in_channel(v_in_source: Message | CallbackQuery, v_in_i_channel: int) -> bool:
    try:
        chat_member = await bot.get_chat_member(v_in_i_channel, v_in_source.from_user.id)
        logger.debug(f"is_user_in_channels user={standart_user_arguments(v_in_source)} {v_in_i_channel} {chat_member.status=}")
        if chat_member.status in ["kicked", "left"]:
            return True
        return True
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: v_in_source.from_user.id, "user": standart_user_arguments(v_in_source)})
        return None

