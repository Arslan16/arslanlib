import sys
import logging
import inspect
import json

from traceback import TracebackException
from datetime import datetime

from aiogram import Dispatcher
from aiogram.types import Message, CallbackQuery, Update
from aiogram.fsm.storage.base import StorageKey
from loguru import logger
from sqlalchemy.ext.asyncio import async_sessionmaker

# Internal :
from .models import LogTable
from .init_settings import (
    bot,
    dispatcher,
    project_settings,
    ENGINE
)


LOG_TIME_FORMAT = "%H:%M:%S %d.%m.%Y"
STANDART_DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S.%f"
LOGGER_ASYNC_SESSIONMAKER = async_sessionmaker(ENGINE)

log_i_user_id = LogTable.i_user_id.name
user = "user"


def successful_save(v_in_model):
    return f"Запиcь в {v_in_model.__tablename__} успешна!"


def successful_update(v_in_model):
    return f"Запиcь в {v_in_model.__tablename__} успешно обновлена!"


def successful_delete(v_in_model):
    return f"Запиcь в {v_in_model.__tablename__} успешно удалена!"


def username_if_exists(v_in_s_username: str | None):
    return f"@{v_in_s_username}\n" if isinstance(v_in_s_username, str) else ""


def standart_user_arguments(source: CallbackQuery | Message):
    """
    return pairs\n
    "user_id" : source.from_user.id\n
    "first_name" : source.from_user.first_name\n
    "last_name" : source.from_user.last_name *Optional\n
    "username" : source.from_user.username *Optional\n
    """
    if isinstance(source, (CallbackQuery, Message)):
        dict_user = {
            "user_id" : source.from_user.id,
            "first_name" : source.from_user.first_name
        }

        if source.from_user.last_name is not None:
            dict_user["last_name"] = source.from_user.last_name

        if source.from_user.username is not None:
            dict_user["username"] = source.from_user.username
        return dict_user
    else:
        return {"error": "source is not Message or CallbackQuery"}


async def save_to_t_log(
    v_in_i_user_id: int,
    v_in_msg: str,
    v_in_module: str,
    v_in_function: str,
    v_in_dict_log_data: dict,
    v_in_type: str = "INFO"
):
    try:
        incoming_data = LogTable(
            i_user_id = v_in_i_user_id,
            s_msg = str(v_in_msg),
            s_module = str(v_in_module),
            s_function = str(v_in_function),
            json_data = v_in_dict_log_data,
            s_type = str(v_in_type),
            dt_dateupd = datetime.now()
        )
        async with LOGGER_ASYNC_SESSIONMAKER() as session, session.begin():
            session.add(incoming_data)
            await session.commit()
                #logger.info(successful_save(Log))
    except Exception as e:
        logger.error(f'Ошибка при save_to_t_log: {e}')


async def write_log_info(
    v_in_msg: str="",
    v_in_dict_log_data: dict={}
):
    current_frame = inspect.currentframe()
    if current_frame is not None:
        calling_frame = current_frame.f_back
        s_function_name = calling_frame.f_code.co_name
        i_line_num = calling_frame.f_lineno
        s_file_name = calling_frame.f_code.co_filename.split("/")[-1]
        i_chat_id = v_in_dict_log_data.get(log_i_user_id)

        logger.bind(
            location=f"{s_file_name}:{i_line_num}",
            function=s_function_name,
            payload=json.dumps(v_in_dict_log_data, indent=4, ensure_ascii=False),
        ).info(f"{v_in_msg}")
        await save_to_t_log(
            i_chat_id,
            v_in_msg,
            s_file_name,
            s_function_name,
            v_in_dict_log_data,
            "INFO"
        )


async def write_log_error(
    v_in_error: Exception | str,
    v_in_dict_log_data: dict={},
    v_in_bool_send_bug_report=project_settings.SEND_REPORT
):
    i_chat_id = v_in_dict_log_data.get(log_i_user_id)
    if isinstance(v_in_error, Exception):
        tb: TracebackException = TracebackException.from_exception(v_in_error)
        if tb.stack:
            origin = tb.stack[-1]
            s_file_name = origin.filename.split("/")[-1]      # путь к файлу
            i_line_num = origin.lineno        # номер строки
            s_function_name = origin.name          # имя функции/хэндлера
            logger.bind(
                location=f"{s_file_name}:{i_line_num}",
                function=s_function_name,
                payload=json.dumps(v_in_dict_log_data, indent=4, ensure_ascii=False)
            ).error(f"{type(v_in_error)} {v_in_error}")
            await save_to_t_log(
                i_chat_id,
                str(v_in_error),
                s_file_name,
                s_function_name,
                v_in_dict_log_data,
                "ERROR"
            )
    else:
        current_frame = inspect.currentframe()
        calling_frame = current_frame.f_back
        s_function_name = calling_frame.f_code.co_name
        i_line_num = calling_frame.f_lineno
        s_file_name = calling_frame.f_code.co_filename.split("/")[-1]
        logger.bind(
            location=f"{s_file_name}:{i_line_num}",
            function=s_function_name,
            payload=json.dumps(v_in_dict_log_data, indent=4, ensure_ascii=False),
        ).error(f"{v_in_error}")
        await save_to_t_log(
            i_chat_id,
            v_in_error,
            s_file_name,
            s_function_name,
            v_in_dict_log_data,
            "ERROR"
        )
    try:
        if isinstance(bot.settings.i_bug_report_chat, int)\
        and v_in_bool_send_bug_report is True:
            await bot.send_message(
                bot.settings.i_bug_report_chat,
                f"{s_file_name}:{i_line_num} {s_function_name} {v_in_error}",
                save_message=False
            )
    except Exception as e:
        logger.error(e)


class InterceptHandler(logging.Handler):
    def add_default_extras(self, record) -> bool:
        extra = record["extra"]
        extra.setdefault("location", "")
        extra.setdefault("function", "")
        extra.setdefault("payload", "")
        return True

    def __init__(self):
        super().__init__()
        # Патчер, который гарантирует наличие default-extra полей

        # создаём свой логгер с этим патчем
        self.logger = logger.patch(self.add_default_extras)

    def emit(self, record):
        try:
            level = self.logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        self.logger.opt(
            depth=6,
            exception=record.exc_info
        ).log(
            level, record.getMessage()
        )


intercept_handler = InterceptHandler()


def patch_all_loggers(
    v_in_i_logging_level: int
):
    """Патчит все логгеры, включая создаваемые в будущем."""
    global logger

    logger = logger.patch(intercept_handler.add_default_extras)
    # Перехват root логгера
    logging.root.handlers = [intercept_handler]
    logging.root.setLevel(v_in_i_logging_level)

    # Перехват уже существующих логгеров
    for name in list(logging.root.manager.loggerDict.keys()):
        log = logging.getLogger(name)
        log.handlers = [intercept_handler]
        log.propagate = False

    # Если кто-то не указал логгер — перехватим fallback
    logging.lastResort = intercept_handler


def init_loguru_logging(
    v_in_i_logging_level: int
):
    logger.remove()
    logger.level("INFO", color="<green>")
    logger.add(
        sys.stdout,
        colorize=True,
        filter=intercept_handler.add_default_extras,
        format=(
            "\n<green>{time:HH:mm:ss DD.MM.YYYY}</green> | "
            "<green><level>{level: <5}</level></green> | "
            "\n<fg #ff8c00>{extra[location]}</> "
            "<magenta>{extra[function]}</> "
            "\n<level>{message}</level> | "
            "\n<cyan>{extra[payload]}</>"
        ),
        level=v_in_i_logging_level,
    )

    patch_all_loggers(v_in_i_logging_level)


async def get_user_state(
    update: Update,
    dispatcher: Dispatcher
):
    if update.message:
        chat_id = update.message.chat.id
        user_id = update.message.from_user.id
    elif update.callback_query:
        chat_id = update.callback_query.message.chat.id
        user_id = update.callback_query.from_user.id
    else:
        return None
    key = StorageKey(bot_id=bot.settings.id, chat_id=chat_id, user_id=user_id)
    return await dispatcher.storage.get_state(key)


def format_update_debug(
    v_in_source: CallbackQuery | Message
) -> str:
    lines = [f"{k}: {v}" for k, v in standart_user_arguments(v_in_source).items()]
    if isinstance(v_in_source, CallbackQuery):
        lines.append(f"callback_data: {v_in_source.data!r}")
    if isinstance(v_in_source, Message):
        lines.append(f"text: {v_in_source.text}")
    return "\n".join(lines)


async def debug_update(
    v_in_update: Update
):
    if v_in_update.message or v_in_update.callback_query:
        state = await get_user_state(v_in_update, dispatcher)
        src = v_in_update.message or v_in_update.callback_query
        logger.debug(
            f"\n{'-'*50}\n"
            f"AIOGRAM UPDATE DEBUG INFO\n"
            f"STATE: {state}\n"
            f"{format_update_debug(src)}"
            f"\n{'-'*50}"
        )
