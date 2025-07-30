import openpyxl
import os
import re
from openpyxl.utils import get_column_letter
from aiogram import F
from aiogram.types import FSInputFile
from sqlalchemy import select, delete, or_, and_, exists, update, func, distinct
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import timedelta, datetime, time

from .custom_logger import *
from .states import *
from .database_utils import *
from .message_utils import *
from .model_registry import models_registrator


private_chat = F.chat.type == "private"


async def save_clients_to_excel(v_in_l_clients: list[Table], v_in_s_file_path: str, v_in_table: Table) -> None:
    try:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Clients"
        columns = [column.name for column in v_in_table.__table__.columns]
        # Заголовки
        ws.append(columns)

        # Заполнение данными
        for client in v_in_l_clients:
            ws.append([getattr(client, column_name) for column_name in columns])

        # Сохранение в файл
        wb.save(v_in_s_file_path)
    except Exception as exc:
        await write_log_error(exc, {})


async def export_from_table_and_send(v_in_i_user_id: int, v_in_dt_start_date: datetime, v_in_dt_end_date: datetime, v_in_table: Table, session: AsyncSession) -> None:
    clients = await get_from_table_by_date_range(v_in_dt_start_date, v_in_dt_end_date, v_in_table, session)
    # Сохранение в Excel
    file_path = f"{v_in_i_user_id}_{v_in_table.__tablename__}.xlsx"
    await save_clients_to_excel(clients, file_path, v_in_table)
    # Отправка файла пользователю
    await send_excel_to_user(v_in_i_user_id, file_path)
    os.remove(file_path)


def get_date_by_weekday(v_in_i_target_day: int, now: datetime | None = None) -> str:
    if not 1 <= v_in_i_target_day <= 7:
        return ""

    now = now or datetime.now()
    today = now.date()
    # Python: 0=Mon … 6=Sun; target_day: 1=Mon…7=Sun
    current_py = now.weekday()
    target_py  = v_in_i_target_day - 1

    # сколько дней вперёд
    delta = (target_py - current_py) % 7

    if delta == 0:
        cutoff = time(10, 10)
        if (now.time() <= cutoff and current_py == 6) or (current_py != 6):
            result_date = today
        else:
            result_date = today + timedelta(days=7)
    else:
        result_date = today + timedelta(days=delta)

    return result_date.strftime("%Y-%m-%d")


def is_number_correct(v_in_s_phone: str) -> bool:
    v_in_s_phone = v_in_s_phone.replace("-", "").replace(" ", "").replace("+", "")
    pattern = r"^(?:7[3-9]\d{9}|8[3-9]\d{9})$"
    return bool(re.match(pattern, v_in_s_phone))


async def get_users_by_date_range_for_newsletter(v_in_start_date: datetime, v_in_end_date: datetime, v_in_session: AsyncSession):
    try:
        stmt = select(distinct(models_registrator.UserTable.i_user_id)
                    ).where(models_registrator.UserTable.dt_dateupd.between(v_in_start_date, v_in_end_date))
        debug_compile_sql_queries(stmt)
        result = await v_in_session.execute(stmt)
        result = list(result.all())
        logger.debug(result)
        return result
    except Exception as exc:
        await write_log_error(exc)

