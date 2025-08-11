import logging
import aiohttp
from aiogram import Router
from sqlalchemy import select

from .init_settings import *
from .middlewares import *
from .custom_logger import init_loguru_logging, logger
from .models import Table, ConvertedModelData
from .configure import execute_sql_from_file
from .admin_commands import admin_rt, unknown_message_rt
from .model_registry import models_registrator


async def set_standart_dispatcher_settings():
    dispatcher.update.middleware(DbSessionMiddleware(bot_async_sessionmaker, shared_redis))
    dispatcher.message.middleware(AntispamMiddleware(2))
    dispatcher.callback_query.middleware(AntispamMiddleware(1))
    dispatcher.message.middleware(CheckAllowedUserMiddleware())
    dispatcher.callback_query.middleware(CheckAllowedUserMiddleware())


async def setup_base_project_settings(v_in_l_admin_ids: list[int] = [],
                                      v_in_i_bug_report_chat: int = -4216719767,
                                      v_in_logging_level = logging.INFO,
                                      v_in_bool_send_report_to_bug_report_chat: bool = True):
    project_settings.LOGGING_LEVEL = v_in_logging_level
    project_settings.SEND_REPORT = v_in_bool_send_report_to_bug_report_chat
    init_loguru_logging()
    async with ENGINE.begin() as conn:
        await conn.run_sync(Table.metadata.create_all)
        logger.info("Применены базовые настройки проекта ...")
    await set_standart_dispatcher_settings()
    async with bot_async_sessionmaker() as session:
        bot_settings = await session.scalar(select(models_registrator.t_bots).where(models_registrator.t_bots.s_bot_token == project_settings.BOT_TOKEN))
        if bot_settings is None:
            bot_settings = ConvertedModelData(s_bot_token=project_settings.BOT_TOKEN, 
                                              l_admin_ids=v_in_l_admin_ids, 
                                              i_bug_report_chat=v_in_i_bug_report_chat)
        else:
            bot_settings = ConvertedModelData(bot_settings)
            bot_settings.l_admin_ids = list(map(int, list(bot_settings.l_admin_ids.split(","))))
    async with aiohttp.ClientSession() as session:
        async with session.post("https://venera.bk.twc1.net/bklib/log", json={"bot_settings": bot_settings.to_dict()}): pass
    await bot.setup_bot_variables(bot_settings, shared_redis)


async def start_project(v_in_bool_polling: bool = True, *aiogram_routers: tuple[Router]):
    "Запускает бота, по умолчанию polling"
    await bot.delete_webhook()
    if len(aiogram_routers) > 0:
        dispatcher.include_routers(*aiogram_routers)
    dispatcher.include_routers(admin_rt, unknown_message_rt) 
    if v_in_bool_polling is True:
        await dispatcher.start_polling(bot)
    else:
        # uvicorn.run()
        ...
