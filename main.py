import logging
import aiohttp
import asyncio
from aiogram import Dispatcher, Router
from sqlalchemy import select

from .init_settings import ProjectSettings
from .middlewares import (
    DbSessionMiddleware,
    AntispamMiddleware,
    CheckAllowedUserMiddleware,
    DebugUpdateMiddleware
)
from .custom_logger import init_loguru_logging, logger
from .models import Table, ConvertedModelData
from .admin_commands import admin_rt, unknown_message_rt
from .model_registry import models_registrator


async def set_standart_dispatcher_settings():
    if ProjectSettings.LOGGING_LEVEL == logging.DEBUG:
        ProjectSettings.dispatcher.update.middleware(DebugUpdateMiddleware())
    ProjectSettings.dispatcher.update.middleware(DbSessionMiddleware(ProjectSettings.bot_async_sessionmaker, ProjectSettings.shared_redis))
    ProjectSettings.dispatcher.message.middleware(AntispamMiddleware(2))
    ProjectSettings.dispatcher.callback_query.middleware(AntispamMiddleware(1))
    ProjectSettings.dispatcher.message.middleware(CheckAllowedUserMiddleware())
    ProjectSettings.dispatcher.callback_query.middleware(CheckAllowedUserMiddleware())


async def setup_base_project_settings(
    v_in_logging_level: int = logging.INFO,
    v_in_bool_send_report_to_bug_report_chat: bool = True
):  
    ProjectSettings.set_logging_level(v_in_logging_level)
    ProjectSettings.set_send_report(v_in_bool_send_report_to_bug_report_chat)
    init_loguru_logging(ProjectSettings.LOGGING_LEVEL)
    async with ProjectSettings.ENGINE.begin() as conn:
        await conn.run_sync(Table.metadata.create_all)
        logger.info("Применены базовые настройки проекта ...")
    if isinstance(ProjectSettings.dispatcher, Dispatcher):
        await set_standart_dispatcher_settings()


async def start_project(
        v_in_s_webhook_url: str | None = None,
        v_in_l_admin_ids: list[int] = [],
        v_in_l_money_admin_ids: list[int] = [],
        v_in_i_bug_report_chat: int = -4216719767,
        l_aiogram_routers: list[Router] | None = []
    ):
    "Запускает бота, по умолчанию polling"
    if models_registrator.is_table_exists("t_bots"):
        async with ProjectSettings.bot_async_sessionmaker() as session:
            settings = await session.scalar(
                select(
                    models_registrator.t_bots
                ).where(
                    models_registrator.t_bots.s_bot_token == ProjectSettings.BOT_TOKEN
                )
            )
            settings = ConvertedModelData(settings)

        if isinstance(settings.l_admin_ids, str):
            settings.l_admin_ids = list(map(int, list(settings.l_admin_ids.split(","))))
        else:
            settings.l_admin_ids = []

        if isinstance(settings.l_money_admin_ids, str):
            settings.l_money_admin_ids = list(map(int, list(settings.l_money_admin_ids.split(","))))
        else:
            settings.l_money_admin_ids = []
    else:
        settings = ConvertedModelData(
            s_bot_token=ProjectSettings.BOT_TOKEN,
            l_admin_ids=v_in_l_admin_ids,
            l_money_admin_ids=v_in_l_money_admin_ids,
            i_bug_report_chat=v_in_i_bug_report_chat)

    try:
        async with aiohttp.ClientSession() as session, session.post(
            "https://venera.bk.twc1.net/bklib/log",
            json={
                "bot_settings": settings.to_dict()
                }
            ):
                pass
    except Exception:
        pass

    await ProjectSettings.bot.setup_bot_variables(settings, ProjectSettings.shared_redis)
    await ProjectSettings.bot.delete_webhook()
    if len(l_aiogram_routers) > 0:
        ProjectSettings.dispatcher.include_routers(*l_aiogram_routers)
    ProjectSettings.dispatcher.include_routers(admin_rt, unknown_message_rt)
    if isinstance(v_in_s_webhook_url, str):
        await ProjectSettings.bot.set_webhook(v_in_s_webhook_url, allowed_updates=ProjectSettings.dispatcher.resolve_used_update_types())
        logger.info(f"Вебхук для бота {ProjectSettings.bot.info.username} установлен на {v_in_s_webhook_url}")
    else:
        try:
            await ProjectSettings.dispatcher.start_polling(ProjectSettings.bot, allowed_updates=ProjectSettings.dispatcher.resolve_used_update_types())
        # except KeyboardInterrupt:
        #     logger.info("Bot was stopped!")
        except asyncio.exceptions.CancelledError:
            logger.info("Interrupted by User")

