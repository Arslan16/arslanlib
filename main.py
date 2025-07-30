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
                                      v_in_i_bug_report_chat: int = -4216719767):
    init_loguru_logging()
    async with ENGINE.begin() as conn:
        await conn.run_sync(Table.metadata.create_all)
        logger.info("Применены базовые настройки проекта ...")
    await set_standart_dispatcher_settings()
    async with bot_async_sessionmaker() as session:
        bot_settings = await session.scalar(select(models_registrator.BotTable).where(models_registrator.BotTable.s_bot_token == project_settings.BOT_TOKEN))
        if bot_settings is None:
            bot_settings = ConvertedModelData(s_bot_token=project_settings.BOT_TOKEN, 
                                              l_admin_ids=v_in_l_admin_ids, 
                                              i_bug_report_chat=v_in_i_bug_report_chat)
        else:
            bot_settings = ConvertedModelData(bot_settings)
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


def print_manual():
    "Печатает руководство по использованию стандартной библиотеки"
    print("""
    Краткое руководство по стандартной библиотеке!
    В корне проекта помимо самой папки standart_library необходимо иметь файлы .env с переменными:
    _____________________________________________________________
    BOT_TOKEN # Токен бота
    HOST # 'localhost' или домен на котором будет работать бот
    PORT # порт для FastAPI 
    DB_NAME # Имя вашей базы данных. Обычно `project_name`_db
    DB_USER # Имя пользователя для подключения к базе postgresql
    DB_PASSWORD # Пароль пользователя для подключения к базе postgresql
    ______________________________________________________________
    
    Перед началом работы с ботом необходимо вручную создать базу данных, указанную в DB_NAME
    
    Для настройки бота, (создания администраторов, указании bug report чата необходимо в корне проекта создать файл base.sql
    с таким скриптом:
    ______________________________________________________________
    DELETE FROM t_bots;
    --END
    INSERT INTO t_bots(id, s_bot_token, l_admin_ids, i_bug_report_chat) VALUES
    (1, 'BOT_TOKEN', '{Список id админов}'::bigint[], -4216719767);
    ______________________________________________________________
    
    Чтобы запустить проект необходимо из standart_library.main.py импортировать и вызвать async функцию setup_base_project_settings
    Базовые объекты такие как aiogram.Bot aiogram.Dispatcher будут создан с BOT_TOKEN указанным в .env автоматически, для их использования
    импортируйте bot и dispatcher вместе с setup_base_project_settings и используйте в проекте. Своего bot создавать не нужно
          
    После всех ваших настроек запустите проект через функцию await start_project
    """)