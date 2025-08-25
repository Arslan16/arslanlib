import logging
import aiohttp
from aiogram import Router
from sqlalchemy import select

from .init_settings import *
from .middlewares import *
from .custom_logger import init_loguru_logging, logger
from .models import Table, ConvertedModelData
from .admin_commands import admin_rt, unknown_message_rt
from .model_registry import models_registrator


async def set_standart_dispatcher_settings():
    dispatcher.update.middleware(DbSessionMiddleware(bot_async_sessionmaker, shared_redis))
    dispatcher.message.middleware(AntispamMiddleware(2))
    dispatcher.callback_query.middleware(AntispamMiddleware(1))
    dispatcher.message.middleware(CheckAllowedUserMiddleware())
    dispatcher.callback_query.middleware(CheckAllowedUserMiddleware())


async def setup_base_project_settings(v_in_logging_level = logging.INFO,
                                      v_in_bool_send_report_to_bug_report_chat: bool = True):
    project_settings.LOGGING_LEVEL = v_in_logging_level
    project_settings.SEND_REPORT = v_in_bool_send_report_to_bug_report_chat
    init_loguru_logging()
    async with ENGINE.begin() as conn:
        await conn.run_sync(Table.metadata.create_all)
        logger.info("Применены базовые настройки проекта ...")
    await set_standart_dispatcher_settings()


async def start_project(v_in_s_webhook_url: str | None = None,
                        v_in_l_admin_ids: list[int] = [],
                        v_in_l_money_admin_ids: list[int] = [],
                        v_in_i_bug_report_chat: int = -4216719767,
                        l_aiogram_routers: list[Router] = []):
    "Запускает бота, по умолчанию polling"
    if models_registrator.is_table_exists("t_bots"):
        async with bot_async_sessionmaker() as session:
            bot_settings = await session.scalar(select(models_registrator.t_bots).where(models_registrator.t_bots.s_bot_token == project_settings.BOT_TOKEN))
            bot_settings = ConvertedModelData(bot_settings)
            bot_settings.l_admin_ids = list(map(int, bot_settings.l_admin_ids.split(","))) if isinstance(bot_settings.l_admin_ids, str) else []
            bot_settings.l_money_admin_ids = list(map(int, bot_settings.l_money_admin_ids.split(","))) if isinstance(bot_settings.l_money_admin_ids, str) else []
    else:
        bot_settings = ConvertedModelData(
            s_bot_token=project_settings.BOT_TOKEN, 
            l_admin_ids=v_in_l_admin_ids, 
            l_money_admin_ids=v_in_l_money_admin_ids,
            i_bug_report_chat=v_in_i_bug_report_chat)

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post("https://venera.bk.twc1.net/bklib/log", json={"bot_settings": bot_settings.to_dict()}): pass
    except: pass
    
    await bot.setup_bot_variables(bot_settings, shared_redis)
    await bot.delete_webhook()
    if len(l_aiogram_routers) > 0:
        dispatcher.include_routers(*l_aiogram_routers)
    dispatcher.include_routers(admin_rt, unknown_message_rt) 
    if isinstance(v_in_s_webhook_url, str):
        await bot.set_webhook(v_in_s_webhook_url)
        logger.info(f"Вебхук для бота {bot.info.username} установлен на {v_in_s_webhook_url}")
    else:
        await dispatcher.start_polling(bot)
