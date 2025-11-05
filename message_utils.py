import asyncio

from typing import Any

from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import CallbackQuery, Message, FSInputFile, ContentType
from sqlalchemy import update, select
from sqlalchemy.ext.asyncio import AsyncSession

from .init_settings import ProjectSettings
from .custom_logger import (
    username_if_exists,
    logger,
    log_i_user_id,
    write_log_error,
    standart_user_arguments
)
from .models import ConvertedModelData, debug_compile_sql_queries
from .model_registry import models_registrator
from .source import dict_bot_methods
from .keyboards import get_keyboard_with_urls_to_newsletter


async def send_message_to_admin(v_in_msg: str, v_in_source: Message | CallbackQuery) -> None:
    try:
        s_txt = (
            f"id:{v_in_source.from_user.id}\n"
            f"{username_if_exists(v_in_source.from_user.username)}\n"
            f"Имя: {v_in_source.from_user.first_name}\n\n"
            f"{v_in_msg}"
        )
        for chat in ProjectSettings.bot.settings.l_admin_ids:
            try:
                await ProjectSettings.bot.send_message(chat, s_txt, save_message=False)
            except Exception as exc:
                await write_log_error(exc, {log_i_user_id: chat})
    except Exception as exc:
        await write_log_error(
            exc,
            {
                log_i_user_id: v_in_source.from_user.id,
                "user": standart_user_arguments(v_in_source)
            }
        )


async def send_plain_text_to_admin(v_in_msg: str) -> None:
    try:
        for chat in ProjectSettings.bot.settings.l_admin_ids:
            try:
                await ProjectSettings.bot.send_message(chat, v_in_msg)
            except Exception as exc:
                logger.error(exc)
    except Exception as exc:
        await write_log_error(exc)


async def send_excel_to_user(
    v_in_i_user_id: int,
    v_in_s_file_path: str
):
    await ProjectSettings.bot.send_document(v_in_i_user_id, FSInputFile(v_in_s_file_path))


async def is_user_in_channel(
    v_in_source: Message | CallbackQuery,
    v_in_i_channel: int
) -> bool:
    try:
        chat_member = await ProjectSettings.bot.get_chat_member(v_in_i_channel, v_in_source.from_user.id)
        logger.debug(
            f"is_user_in_channels user={standart_user_arguments(v_in_source)} "
            f"{v_in_i_channel} {chat_member.status=}"
        )
        return chat_member.status in ["kicked", "left"]
    except Exception as exc:
        await write_log_error(
            exc,
            {
                log_i_user_id: v_in_source.from_user.id,
                "user": standart_user_arguments(v_in_source)
            }
        )
        return None


async def send_newsletter(
    v_in_i_sender_id: int,
    v_in_dict_data: dict[str, Any],
    v_in_l_chats: list[tuple[int, int]],
    v_in_session: AsyncSession
):
    try:
        for chat in ProjectSettings.bot.settings.l_admin_ids:
            try:
                if chat != v_in_i_sender_id:
                    await ProjectSettings.bot.send_message(
                        chat_id=chat,
                        text=f"Рассылка:\n{v_in_dict_data.get('s_text')}",
                        save_message=False
                    )
            except Exception as e:
                logger.error(e)
        report = ["Отчет о рассылке\nuser_id user_name status\n\n"]
        stmt = update(models_registrator.t_bots).values(bool_sending_active=True)
        debug_compile_sql_queries(stmt)
        await v_in_session.execute(stmt)
        await v_in_session.commit()

        stmt = select(
            models_registrator.t_bots
        ).where(
            models_registrator.t_bots.s_bot_token == ProjectSettings.bot.token
        )
        ProjectSettings.bot.settings = ConvertedModelData(await v_in_session.scalar(stmt))
        if isinstance(ProjectSettings.bot.settings.l_admin_ids, str):
            ProjectSettings.bot.settings.l_admin_ids = list(map(int, list(ProjectSettings.bot.settings.l_admin_ids.split(","))))
        else:
            ProjectSettings.bot.settings.l_admin_ids = []

        if isinstance(ProjectSettings.bot.settings.l_money_admin_ids, str):
            ProjectSettings.bot.settings.l_money_admin_ids = list(map(int, list(ProjectSettings.bot.settings.l_money_admin_ids.split(","))))
        else:
            ProjectSettings.bot.settings.l_money_admin_ids = []

        for chat in ProjectSettings.bot.settings.l_admin_ids:
            try:
                await ProjectSettings.bot.send_message(
                    chat_id=chat,
                    text=f'всего пользователей: {len(v_in_l_chats)}',
                    save_message=False
                )
            except Exception as e:
                logger.error(e)

        ikb_markup = get_keyboard_with_urls_to_newsletter(
            v_in_dict_data["dict_newsletter_links"]
        ) if "dict_newsletter_links" in v_in_dict_data else None
        for chat in v_in_l_chats:
            status = ""
            try:
                status += f"id:{chat[0]} "
                if "s_content_type" in v_in_dict_data and "s_file_id" in v_in_dict_data and v_in_dict_data["s_content_type"] in dict_bot_methods:
                    await dict_bot_methods[v_in_dict_data["s_content_type"]](chat[0], v_in_dict_data["s_file_id"], caption=v_in_dict_data.get('s_text'), reply_markup=ikb_markup)
                elif v_in_dict_data.get("s_content_type") == ContentType.VIDEO_NOTE:
                    if len(v_in_dict_data.get('s_text', '')) > 0 and "s_file_id" in v_in_dict_data:
                        await ProjectSettings.bot.send_video_note(chat[0], v_in_dict_data["s_file_id"])
                        await ProjectSettings.bot.send_message(chat[0], v_in_dict_data.get('s_text'), reply_markup=ikb_markup)
                    else:
                        await ProjectSettings.bot.send_video_note(chat[0], v_in_dict_data["s_file_id"], reply_markup=ikb_markup)
                else:
                    await ProjectSettings.bot.send_message(chat[0], v_in_dict_data.get('s_text'), reply_markup=ikb_markup)
                status += "ОК\n"
                report.append(status)
                logger.info(f"send_newsletter id:{chat[0]} OK")
                await asyncio.sleep(2)
            except TelegramRetryAfter as e:
                logger.error(f"{e} \nрассылка отложена на 5 минут")
                for chat_id in ProjectSettings.bot.settings.l_admin_ids:
                    try:
                        await ProjectSettings.bot.send_message(chat_id, str(e), save_message=False)
                    except Exception as e:
                        logger.error(f"admin_commands.py send_message_all Отправка админам {chat} ERROR {e}")
                await asyncio.sleep(300)
                if "s_content_type" in v_in_dict_data and "s_file_id" in v_in_dict_data and v_in_dict_data["s_content_type"] in dict_bot_methods:
                    await dict_bot_methods[v_in_dict_data["s_content_type"]](chat[0], v_in_dict_data["s_file_id"], caption=v_in_dict_data.get('s_text'), reply_markup=ikb_markup)
                elif v_in_dict_data.get("s_content_type") == ContentType.VIDEO_NOTE:
                    if len(v_in_dict_data.get('s_text', '')) > 0 and "s_file_id" in v_in_dict_data:
                        await ProjectSettings.bot.send_video_note(chat[0], v_in_dict_data["s_file_id"])
                        await ProjectSettings.bot.send_message(chat[0], v_in_dict_data.get('s_text'), reply_markup=ikb_markup)
                    else:
                        await ProjectSettings.bot.send_video_note(chat[0], v_in_dict_data["s_file_id"], reply_markup=ikb_markup)
                else:
                    await ProjectSettings.bot.send_message(chat[0], v_in_dict_data.get('s_text'), reply_markup=ikb_markup)
                logger.info(f"id:{chat[0]} OK")
                status += "ОК\n"
                report.append(status)
            except Exception as e:
                status += f"BAD {e}\n"
                report.append(status)
                await asyncio.sleep(2)
                logger.error(f'send_newsletter id:{chat[0]} BAD {e}')

        report = " ".join(report)
        logger.info("\n" + report)
        for chat in ProjectSettings.bot.settings.l_admin_ids:
            try:
                await ProjectSettings.bot.send_message(chat_id=chat, text=report, save_message=False)
            except Exception as e:
                logger.error(f"admin_commands.py send_message_all Отправка админам {chat} ERROR {e}")
        stmt = update(models_registrator.t_bots).values(bool_sending_active=False)
        debug_compile_sql_queries(stmt)
        await v_in_session.execute(stmt)
        stmt = select(
            models_registrator.t_bots
        ).where(
            models_registrator.t_bots.s_bot_token == ProjectSettings.bot.token
        )
        ProjectSettings.bot.settings = ConvertedModelData(await v_in_session.scalar(stmt))
        if isinstance(ProjectSettings.bot.settings.l_admin_ids, str):
            ProjectSettings.bot.settings.l_admin_ids = list(map(int, list(ProjectSettings.bot.settings.l_admin_ids.split(","))))
        else:
            ProjectSettings.bot.settings.l_admin_ids = []

        if isinstance(ProjectSettings.bot.settings.l_money_admin_ids, str):
            ProjectSettings.bot.settings.l_money_admin_ids = list(map(int, list(ProjectSettings.bot.settings.l_money_admin_ids.split(","))))
        else:
            ProjectSettings.bot.settings.l_money_admin_ids = []
        await v_in_session.commit()
    except Exception as exc:
        await write_log_error(exc)
