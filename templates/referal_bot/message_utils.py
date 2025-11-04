from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from ...init_settings import ProjectSettings
from ...custom_logger import (
    log_i_user_id,
    user,
    username_if_exists,
    write_log_info,
    standart_user_arguments,
    write_log_error
)
from ...database_utils import get_client
from .keyboards import get_money_output_admin_approve_keyboard
from .source import approve_money_output_key
from .model_bases import ClientTableReferalBase


async def send_money_output_request_to_admin(
    v_in_message: Message,
    v_in_client: ClientTableReferalBase,
    v_in_s_output_type:str,
    v_in_i_message_id: int
):
    s_output_type = v_in_s_output_type if isinstance(v_in_s_output_type, str) else ''
    txt = (
        f"id:<code>{v_in_message.from_user.id}</code>\n"
        f"Логин: <code>@{v_in_message.from_user.username}</code>\n"
        f"Имя:<code>{v_in_client.s_fio}</code>\n"
        f"Телефон:<code>{v_in_client.s_phone_number}</code>\n\n"
        f"Желает списать: <code>{v_in_message.text} {s_output_type}</code>"
    )
    await ProjectSettings.bot.send_messages_to_different_users(
        v_in_l_i_user_id=ProjectSettings.bot.settings.l_money_admin_ids,
        v_in_s_text=txt,
        v_in_s_redis_key=approve_money_output_key(v_in_message.from_user.id),
        v_in_reply_markup=get_money_output_admin_approve_keyboard(
            v_in_quantity=v_in_message.text,
            v_in_user_id=v_in_message.from_user.id,
            v_in_i_message_id=v_in_i_message_id
        )
    )


async def send_to_admin_notification_about_new_referal(
    v_in_message: Message,
    v_in_sponsor_id: int,
    v_in_session: AsyncSession
):
    client = await get_client(v_in_sponsor_id, v_in_session)
    if client is not None:
        s_txt = (
            "Новый реферал перещел по ссылке:\n"
            f"id:{v_in_message.from_user.id}\n"
            f"{username_if_exists(v_in_message.from_user.username)}"
            f"Имя: {v_in_message.from_user.first_name}\n\n"
            "Спонсор:\n"
            f"id:{client.i_user_id}\n"
            f"ФИО: {client.s_fio}\n"
            f"Телефон: {client.s_phone_number}\n"
        )
        for chat_id in ProjectSettings.bot.settings.l_admin_ids:
            try:
                await ProjectSettings.bot.send_message(chat_id, s_txt, save_message=False)
            except Exception as exc:
                logger.error(exc)
        await write_log_info(
            "Информация о новом реферале спонсора отправлена админам",
            {
                log_i_user_id: v_in_message.from_user.id,
                user: standart_user_arguments(v_in_message),
                "client": client.to_dict()
            }
        )
    else:
        write_log_info(
            "Спонсор не извлечен из базы данных",
            {
                log_i_user_id: v_in_message.from_user.id,
                user: standart_user_arguments(v_in_message),
                "i_sponsor_id": v_in_sponsor_id
            }
        )


async def send_to_sponsor_notification_about_new_referal(
    v_in_message: Message,
    v_in_i_sponsor_id: int
):
    try:
        s_txt = (
            f"По вашей реферальной ссылке перешел новый реферал:\n"
            f"id:{v_in_message.from_user.id}\n"
            f"{username_if_exists(v_in_message.from_user.username)}"
            f"Имя:{v_in_message.from_user.first_name}"
        )
        await ProjectSettings.bot.send_message(v_in_i_sponsor_id, s_txt, save_message=False)
        await write_log_info(
            "Уведомление о новом реферале отправлено спонсору",
            {
                log_i_user_id: v_in_message.from_user.id,
                user: standart_user_arguments(v_in_message),
                "i_sponsor_id": v_in_i_sponsor_id
            }
        )
    except Exception as exc:
        await write_log_error(
            exc,
            {
                log_i_user_id: v_in_message.from_user.id,
                "i_sponsor_id": v_in_i_sponsor_id
            }
        )
