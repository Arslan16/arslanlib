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

from .models import *
from models import *


private_chat = F.chat.type == "private"


async def save_to_t_users(v_in_source: Message | CallbackQuery, v_in_session: AsyncSession):
    try:
        incoming_user = UserTable(
            i_user_id=v_in_source.from_user.id,
            s_firstname=v_in_source.from_user.first_name,
            s_lastname=v_in_source.from_user.last_name,
            s_username=v_in_source.from_user.username,
            s_language_code=v_in_source.from_user.language_code,
            bool_is_premium=v_in_source.from_user.is_premium or False
        )
        v_in_session.add(incoming_user)
        await v_in_session.commit()
    except Exception as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {log_i_user_id: v_in_source.from_user.id, user: standart_user_arguments(v_in_source)})
    

async def send_excel_to_user(v_in_i_user_id: int, v_in_s_file_path: str):
    # Отправляем документ пользователю
    document = FSInputFile(v_in_s_file_path)
    await bot.send_document(v_in_i_user_id, document)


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
        

async def get_from_table_by_date_range(v_in_start_date: datetime, v_in_end_date: datetime, v_in_table: Table, v_in_session: AsyncSession) -> list[Table]:
    try:
        stmt = select(v_in_table).where(
            v_in_table.dt_dateupd.between(v_in_start_date, v_in_end_date)
        ).distinct()
        debug_compile_sql_queries(stmt)
        result = await v_in_session.execute(stmt)
        return result.scalars().all()
    except Exception as exc:
        await write_log_error(exc, {"start_date": v_in_start_date.isoformat(), "end_date": v_in_end_date.isoformat()})
        return []


async def export_from_table_and_send(v_in_i_user_id: int, v_in_dt_start_date: datetime, v_in_dt_end_date: datetime, v_in_table: Table, session: AsyncSession) -> None:
    clients = await get_from_table_by_date_range(v_in_dt_start_date, v_in_dt_end_date, v_in_table, session)
    # Сохранение в Excel
    file_path = f"{v_in_i_user_id}_{v_in_table.__tablename__}.xlsx"
    await save_clients_to_excel(clients, file_path, v_in_table)
    # Отправка файла пользователю
    await send_excel_to_user(v_in_i_user_id, file_path)
    os.remove(file_path)



async def save_to_t_disallowed_users(v_in_i_user_id: int, v_in_s_username: str | None, v_in_session: AsyncSession) -> None:
    try:
        incoming_disallowed_user = DisallowedUserTable(
            i_user_id=v_in_i_user_id,
            s_username=v_in_s_username
        )
        v_in_session.add(incoming_disallowed_user)
        await v_in_session.commit()
        await write_log_info(successful_save(DisallowedUserTable), {log_i_user_id: v_in_i_user_id, "v_in_s_username": v_in_s_username})
    except Exception as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {log_i_user_id: v_in_i_user_id, "v_in_s_username": v_in_s_username})


async def remove_user_from_disallowed_user(v_in_i_user_id: int | None, v_in_s_username: str | None, v_in_session: AsyncSession) -> None:
    try:
        if isinstance(v_in_i_user_id, int):
            stmt = delete(DisallowedUserTable).where(DisallowedUserTable.i_user_id == v_in_i_user_id)
            debug_compile_sql_queries(stmt)
            await v_in_session.execute(stmt)
            await v_in_session.commit()
            await write_log_info(successful_delete(DisallowedUserTable), {"user_id": v_in_i_user_id, "username": v_in_s_username})
        elif isinstance(v_in_s_username, str):
            stmt = delete(DisallowedUserTable).where(DisallowedUserTable.s_username == v_in_s_username)
            await v_in_session.execute(stmt)
            debug_compile_sql_queries(stmt)
            await v_in_session.commit()
            await write_log_info(successful_delete(DisallowedUserTable), {"user_id": v_in_i_user_id, "username": v_in_s_username})
        else:
            await write_log_info("Удалить пользователя из t_disallowed_users не удалось. i_user_id и s_username None", {log_i_user_id: v_in_i_user_id, "v_in_s_username": v_in_s_username})
    except Exception as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {log_i_user_id: v_in_i_user_id, "v_in_s_username": v_in_s_username})
    

async def is_disallowed_user_exists(v_in_i_user_id: int | None, v_in_s_username: str | None, v_in_session: AsyncSession) -> bool:
    try:
        result = None
        if isinstance(v_in_i_user_id, int):
            stmt = select(exists(DisallowedUserTable.id)
                         ).where(or_(and_(DisallowedUserTable.i_user_id == v_in_i_user_id, DisallowedUserTable.i_user_id.is_not(None)), 
                                     and_(DisallowedUserTable.s_username == v_in_s_username, DisallowedUserTable.s_username.is_not(None)))
            )
            #debug_compile_sql_queries(stmt)
            result = await v_in_session.scalar(stmt)
        if result is None:
            return False
        return True
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: v_in_i_user_id, "v_in_s_username": v_in_s_username})
        return False
