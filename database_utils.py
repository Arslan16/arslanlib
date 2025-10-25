from datetime import datetime

from aiogram.types import Message, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, exists, or_, and_, distinct

from .models import (
    Table,
    DisallowedUserTable,
    ConvertedModelData,
    debug_compile_sql_queries,
)
from .custom_logger import (
    log_i_user_id,
    user,
    successful_save,
    successful_delete,
    logger,
    write_log_error,
    write_log_info,
    standart_user_arguments
)
from .model_registry import models_registrator


async def save_to_t_users(
    v_in_source: Message | CallbackQuery,
    v_in_session: AsyncSession
):
    try:
        incoming_user = models_registrator.t_users(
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
        await write_log_error(
            exc,
            {
                log_i_user_id: v_in_source.from_user.id,
                user: standart_user_arguments(v_in_source)
            }
        )


async def get_from_table_by_date_range(
    v_in_start_date: datetime,
    v_in_end_date: datetime,
    v_in_table: Table,
    v_in_session: AsyncSession
) -> list[Table]:
    try:
        stmt = select(
            v_in_table
        ).where(
            v_in_table.dt_dateupd.between(v_in_start_date, v_in_end_date)
        ).order_by(v_in_table.id).distinct()
        debug_compile_sql_queries(stmt)
        result = await v_in_session.execute(stmt)
        return result.scalars().all()
    except Exception as exc:
        await write_log_error(
            exc,
            {
                "start_date": v_in_start_date.isoformat(),
                "end_date": v_in_end_date.isoformat()
            }
        )
        return []


async def save_to_t_disallowed_users(
    v_in_i_user_id: int,
    v_in_s_username: str | None,
    v_in_session: AsyncSession
) -> None:
    try:
        incoming_disallowed_user = DisallowedUserTable(
            i_user_id=v_in_i_user_id,
            s_username=v_in_s_username
        )
        v_in_session.add(incoming_disallowed_user)
        await v_in_session.commit()
        await write_log_info(
            successful_save(DisallowedUserTable),
            {
                log_i_user_id: v_in_i_user_id,
                "v_in_s_username": v_in_s_username
            }
        )
    except Exception as exc:
        await v_in_session.rollback()
        await write_log_error(
            exc,
            {
                log_i_user_id: v_in_i_user_id,
                "v_in_s_username": v_in_s_username
            }
        )


async def remove_user_from_disallowed_user(
    v_in_i_user_id: int | None,
    v_in_s_username: str | None,
    v_in_session: AsyncSession
) -> None:
    try:
        if isinstance(v_in_i_user_id, int):
            stmt = delete(
                DisallowedUserTable
            ).where(
                DisallowedUserTable.i_user_id == v_in_i_user_id
            )
            debug_compile_sql_queries(stmt)
            await v_in_session.execute(stmt)
            await v_in_session.commit()
            await write_log_info(
                successful_delete(DisallowedUserTable),
                {
                    log_i_user_id: v_in_i_user_id,
                    "username": v_in_s_username
                }
            )
        elif isinstance(v_in_s_username, str):
            stmt = delete(
                DisallowedUserTable
            ).where(
                DisallowedUserTable.s_username == v_in_s_username
            )
            await v_in_session.execute(stmt)
            debug_compile_sql_queries(stmt)
            await v_in_session.commit()
            await write_log_info(
                successful_delete(DisallowedUserTable),
                {
                    log_i_user_id: v_in_i_user_id,
                    "username": v_in_s_username
                }
            )
        else:
            await write_log_info(
                "Удалить пользователя из t_disallowed_users не удалось",
                {
                    log_i_user_id: v_in_i_user_id,
                    "v_in_s_username": v_in_s_username
                })
    except Exception as exc:
        await v_in_session.rollback()
        await write_log_error(
            exc,
            {
                log_i_user_id: v_in_i_user_id,
                "v_in_s_username": v_in_s_username
            }
        )


async def is_disallowed_user_exists(
    v_in_i_user_id: int | None,
    v_in_s_username: str | None,
    v_in_session: AsyncSession
) -> bool:
    try:
        result = None
        if isinstance(v_in_i_user_id, int):
            stmt = select(
                exists(DisallowedUserTable.id)
            ).where(
                or_(
                    and_(
                            DisallowedUserTable.i_user_id == v_in_i_user_id,
                            DisallowedUserTable.i_user_id.is_not(None)
                        ),
                    and_(
                            DisallowedUserTable.s_username == v_in_s_username,
                            DisallowedUserTable.s_username.is_not(None)
                        )
                    )
            )
            #debug_compile_sql_queries(stmt)
            result = await v_in_session.scalar(stmt)
            return result or False
        return True
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: v_in_i_user_id, "v_in_s_username": v_in_s_username})
        return False


async def get_message_value(
    v_in_s_name: str,
    v_in_session: AsyncSession,
    v_in_i_order_number: int=1
) -> str:
    try:
        stmt = select(models_registrator.t_bot_messages.s_value
                     ).where(models_registrator.t_bot_messages.s_name == v_in_s_name
                     ).where(models_registrator.t_bot_messages.i_order_number == v_in_i_order_number)
        debug_compile_sql_queries(stmt)
        result = await v_in_session.scalar(stmt)
        if result is None:
            return v_in_s_name
        return result.replace("\\n", "\n")
    except Exception as exc:
        await write_log_error(exc, {"s_name": v_in_s_name, "i_order_number": v_in_i_order_number})
        return v_in_s_name


async def get_client(
    v_in_i_user_id: int,
    v_in_session: AsyncSession
):
    try:
        stmt = select(
            models_registrator.t_clients
        ).where(
            models_registrator.t_clients.i_user_id == v_in_i_user_id
        )
        debug_compile_sql_queries(stmt)
        result = await v_in_session.scalar(stmt)
        return ConvertedModelData(result)
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: v_in_i_user_id})


async def get_users_by_date_range_for_newsletter(
    v_in_start_date: datetime,
    v_in_end_date: datetime,
    v_in_session: AsyncSession
):
    try:
        stmt = select(distinct(models_registrator.t_users.i_user_id)
                    ).where(models_registrator.t_users.dt_dateupd.between(v_in_start_date, v_in_end_date))
        debug_compile_sql_queries(stmt)
        result = await v_in_session.execute(stmt)
        result = list(result.all())
        logger.debug(result)
        return result
    except Exception as exc:
        await write_log_error(exc, {"start_date": v_in_start_date.isoformat(), "end_date": v_in_end_date.isoformat()})
