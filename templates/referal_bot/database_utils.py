from sqlalchemy import select, update, exists
from sqlalchemy.ext.asyncio import AsyncSession

from ...custom_logger import (
    log_i_user_id,
    logger,
    successful_save,
    write_log_error,
    write_log_info,
)
from ...models import debug_compile_sql_queries
from ...model_registry import models_registrator


async def get_client_balance(
    v_in_i_user_id: int,
    v_in_session: AsyncSession
) -> int:
    try:
        stmt = select(
            models_registrator.t_clients.i_balance
        ).where(
            models_registrator.t_clients.i_user_id == v_in_i_user_id
        )
        result = await v_in_session.scalar(stmt)
        return result or 0
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: v_in_i_user_id})
        return 0


async def get_referal_levels(
    v_in_session: AsyncSession
):
    try:
        stmt = select(
            models_registrator.t_rewards.i_reward
        ).where(
            models_registrator.t_rewards.i_user_id.is_(None)
        )
        debug_compile_sql_queries(stmt)
        result = await v_in_session.scalars(stmt)
        logger.debug(f"get_referal_levels {result=}")
        if result is None:
            return []
        return sorted([int(res) for res in result])
    except Exception as exc:
        await write_log_error(exc)
        return []


async def get_sponsor_id(
    v_in_i_referal_id: int,
    v_in_session: AsyncSession
) -> int | None:
    try:
        stmt = select(
            models_registrator.t_referals.i_sponsor_id
        ).where(
            models_registrator.t_referals.i_referal_id == v_in_i_referal_id
        )
        debug_compile_sql_queries(stmt)
        result = await v_in_session.scalar(stmt)
        return result
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: v_in_i_referal_id})


async def update_client_balance(
    v_in_i_user_id: int,
    v_in_i_diff: int,
    v_in_session: AsyncSession
) -> None:
    try:
        stmt = update(
            models_registrator.t_clients
        ).values(
            i_balance=models_registrator.t_clients.i_balance + v_in_i_diff
        ).where(
            models_registrator.t_clients.i_user_id == v_in_i_user_id
        )
        debug_compile_sql_queries(stmt)
        await v_in_session.execute(stmt)
        await v_in_session.commit()
        await write_log_info(
            "Баланс в t_clients успешно изменен!",
            {
                log_i_user_id: v_in_i_user_id,
                "v_in_i_diff": v_in_i_diff
            }
        )
    except Exception as exc:
        await v_in_session.rollback()
        await write_log_error(
            exc,
            {
                log_i_user_id: v_in_i_user_id,
                "v_in_i_diff": v_in_i_diff
            }
        )


async def update_reqursive_sponsor_balances(
    v_in_i_user_id: int,
    v_in_session: AsyncSession
):
    l_rewards = await get_referal_levels(v_in_session)
    logger.debug(f"update_reqursive_sponsor_balances {l_rewards=}")
    i_sponsor_id = await get_sponsor_id(v_in_i_user_id, v_in_session)
    for reward in l_rewards:
        logger.debug(f"update_reqursive_sponsor_balances {i_sponsor_id=} {reward=}")
        if isinstance(i_sponsor_id, int):
            await update_client_balance(
                v_in_i_user_id=i_sponsor_id,
                v_in_i_diff=reward,
                v_in_session=v_in_session
            )
            i_sponsor_id = await get_sponsor_id(i_sponsor_id, v_in_session)


async def is_referal_exists(
    v_in_i_user_id: int,
    v_in_session: AsyncSession
) -> bool:
    try:
        stmt = select(
            exists(models_registrator.t_referals.i_referal_id)
        ).where(
            models_registrator.t_referals.i_referal_id == v_in_i_user_id
        )
        result = await v_in_session.scalar(stmt)
        debug_compile_sql_queries(stmt)
        if result is True:
            logger.debug(f"Реферал с id {v_in_i_user_id} обнаружен!")
        else:
            logger.debug(f"Реферал с id {v_in_i_user_id} не обнаружен!")
        return result or False
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: v_in_i_user_id})
        return True


async def is_client_exists(
    v_in_i_user_id: int,
    v_in_session: AsyncSession
) -> bool:
    try:
        stmt = select(
            exists(models_registrator.t_clients.i_user_id)
        ).where(
            models_registrator.t_clients.i_user_id == v_in_i_user_id
        )
        debug_compile_sql_queries(stmt)
        result = await v_in_session.scalar(stmt)
        if result is True:
            logger.debug(f"Клиент с id {v_in_i_user_id} обнаружен!")
        else:
            logger.debug(f"Клиент с id {v_in_i_user_id} не обнаружен!")
        return result or False
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: v_in_i_user_id})
        return False


async def save_to_t_referal(
    v_in_i_referal_id: int,
    v_in_i_sponsor_id: int,
    v_in_session: AsyncSession
):
    try:
        incoming_referal = models_registrator.t_referals(
            i_referal_id=v_in_i_referal_id,
            i_sponsor_id=v_in_i_sponsor_id
        )
        v_in_session.add(incoming_referal)
        await v_in_session.commit()
        await write_log_info(
            successful_save(models_registrator.t_referals),
            {
                log_i_user_id: v_in_i_referal_id,
                "i_sponsor_id": v_in_i_sponsor_id
            }
        )
    except Exception as exc:
        await v_in_session.rollback()
        await write_log_error(
            exc,
            {
            log_i_user_id: v_in_i_referal_id,
            "i_sponsor_id": v_in_i_sponsor_id
            }
        )


async def save_to_t_referal_if_it_is_referal(
    v_in_i_referal_id: int,
    v_in_i_sponsor_id: int,
    v_in_session: AsyncSession
):
    try:
        if isinstance(v_in_i_sponsor_id, int)\
        and await is_client_exists(v_in_i_sponsor_id, v_in_session)\
        and not await is_referal_exists(v_in_i_referal_id, v_in_session):
            await save_to_t_referal(
                v_in_i_referal_id,
                int(v_in_i_sponsor_id),
                v_in_session
            )
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: v_in_i_referal_id})
