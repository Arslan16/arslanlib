import asyncio
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import CallbackQuery, Message, FSInputFile
from sqlalchemy import update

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


async def send_newsletter(v_in_i_sender_id: int, v_in_s_msg:str, v_in_l_chats: list[tuple[int, int]], v_in_session: AsyncSession):
    try:
        for chat in bot.settings.l_admin_ids:
            try:
                if chat != v_in_i_sender_id: await bot.send_message(chat, text=f"Рассылка:\n{v_in_s_msg}")
            except Exception as e:
                logger.error(e)
        report = ["Отчет о рассылке\nuser_id user_name status\n\n"]
        stmt = update(models_registrator.BotTable).values(bool_sending_active=True)
        debug_compile_sql_queries(stmt) 
        await v_in_session.execute(stmt)
        await v_in_session.commit()
        #bot.settings.bool_sending_active = ConvertedModelData(await session.scalar(select(BotTable).where(BotTable.s_bot_token == bot.token)))
        bot.settings = ConvertedModelData(await v_in_session.scalar(select(models_registrator.BotTable).where(models_registrator.BotTable.s_bot_token == bot.token)))
        for chat in bot.settings.l_admin_ids: 
            try:
                await bot.send_message(chat_id=chat, text=f'всего пользователей: {len(v_in_l_chats)}')
            except Exception as e:
                logger.error(e)
        for chat in v_in_l_chats:
            status = ""
            try:
                status += f"id:{chat[0]} "
                await bot.send_message(chat[0], text=v_in_s_msg)
                status += "ОК\n"
                report.append(status)
                logger.info(f"send_newsletter id:{chat[0]} OK")
                await asyncio.sleep(2)
            except TelegramRetryAfter as e:
                logger.error(f"{e} \nрассылка отложена на 5 минут")
                for chat_id in bot.settings.l_admin_ids: 
                    try:
                        await bot.send_message(chat_id, str(e))
                    except Exception as e:
                        logger.error(f"admin_commands.py Отправка админам {e}")
                await asyncio.sleep(300)
                await bot.send_message(chat[0], text=v_in_s_msg)
                logger.info(f"id:{chat[0]} OK")
                status += "ОК\n"
                report.append(status)
            except Exception as e:
                status += f"BAD {e}\n"
                report.append(status)
                await asyncio.sleep(2)
                logger.error(f'send_newsletter id:{chat[0]} BAD {e}')

        report = " ".join(report)
        logger.info(report)
        for chat in bot.settings.l_admin_ids:
            try:
                await bot.send_message(chat_id=chat, text=report)
            except Exception as e:
                logger.error(f"admin_commands.py send_message_all ERROR {e}")
        stmt = update(models_registrator.BotTable).values(bool_sending_active=False)
        debug_compile_sql_queries(stmt)
        await v_in_session.execute(stmt)
        bot.settings = ConvertedModelData(await v_in_session.scalar(select(models_registrator.BotTable).where(models_registrator.BotTable.s_bot_token == bot.token)))
        await v_in_session.commit()
    except Exception as exc:
        await write_log_error(exc)
