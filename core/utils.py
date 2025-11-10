import openpyxl
import os
import re
from aiogram import F
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import timedelta, datetime, time

from .init_settings import ProjectSettings

from .model_bases import Table
from .custom_logger import write_log_error
from .database_utils import get_from_table_by_date_range


private_chat = F.chat.type == "private"


async def save_tabledata_to_excel(
    v_in_l_rows: list[Table],
    v_in_s_file_path: str,
    v_in_table: Table
) -> None:
    try:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = v_in_table.__tablename__
        columns = [column.name for column in v_in_table.__table__.columns]
        # Заголовки
        ws.append(columns)

        # Заполнение данными
        for row in v_in_l_rows:
            ws.append([getattr(row, column_name) for column_name in columns])

        # Сохранение в файл
        wb.save(v_in_s_file_path)
    except Exception as exc:
        await write_log_error(exc, {})


async def export_from_table_and_send(
    v_in_i_user_id: int,
    v_in_dt_start_date: datetime,
    v_in_dt_end_date: datetime,
    v_in_table: Table,
    v_in_session: AsyncSession
) -> None:
    l_rows = await get_from_table_by_date_range(
        v_in_start_date=v_in_dt_start_date,
        v_in_end_date=v_in_dt_end_date,
        v_in_table=v_in_table,
        v_in_session=v_in_session
    )
    # Сохранение в Excel
    file_path = f"{v_in_i_user_id}_{v_in_table.__tablename__}.xlsx"
    await save_tabledata_to_excel(l_rows, file_path, v_in_table)
    # Отправка файла пользователю
    await ProjectSettings.bot.send_local_file(v_in_i_user_id, file_path)
    os.remove(file_path)


def get_date_by_weekday(
    v_in_i_target_day: int,
    v_in_dt_now: datetime | None = None,
    v_in_dt_sunday_cutoff: time | None = None
) -> str:
    i_min_weekday: int = 1
    i_total_week_days: int = 7
    if not i_min_weekday <= v_in_i_target_day <= i_total_week_days:
        return ""

    dt_now = v_in_dt_now or datetime.now()
    today = dt_now.date()

    # Python: 0=Mon … 6=Sun; target_day: 1=Mon…7=Sun
    i_sunday: int = 6
    i_today_weekday = dt_now.weekday()
    target_py  = v_in_i_target_day - 1

    # сколько дней вперёд
    delta = (target_py - i_today_weekday) % i_total_week_days

    if delta == 0:
        if (
            isinstance(v_in_dt_sunday_cutoff, time)\
            and (
                dt_now.time() <= v_in_dt_sunday_cutoff\
                and i_today_weekday == i_sunday
            )
        ) or (i_today_weekday != i_sunday):
            result_date = today
        else:
            result_date = today + timedelta(days=i_total_week_days)
    else:
        result_date = today + timedelta(days=delta)

    return result_date.strftime("%Y-%m-%d")


def is_number_correct(
    v_in_s_phone: str
) -> bool:
    v_in_s_phone = v_in_s_phone.replace("-", "").replace(" ", "").replace("+", "")
    pattern = r"^(?:7[3-9]\d{9}|8[3-9]\d{9})$"
    return bool(re.match(pattern, v_in_s_phone))


def is_url_correct(
    url: str
) -> bool:
    pattern = re.compile(r'^(?:https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?::\d+)?(?:/.*)?|tg://[a-zA-Z0-9_/=?&-]+)$')
    return bool(re.match(pattern, url))


def datetime_now() -> str:
    """Alias for - datetime.now().strftime("%d.%m.%Y %H:%M:%S")"""
    return datetime.now().strftime("%d.%m.%Y %H:%M:%S")
