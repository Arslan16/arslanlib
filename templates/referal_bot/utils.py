from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from ...init_settings import ProjectSettings
from ...model_registry import models_registrator
from ...custom_logger import write_log_error, log_i_user_id


def generate_referal_link(
    v_in_i_user_id: int
) -> str:
    return f"https://t.me/{ProjectSettings.bot.info.username}?start={v_in_i_user_id}"


async def get_count_referals(
    v_in_i_sponsor_id: int,
    v_in_session: AsyncSession
) -> int:
    try:
        stmt = select(
                func.count(models_registrator.t_referals.i_referal_id)
            ).where(models_registrator.t_referals.i_sponsor_id == v_in_i_sponsor_id
        )
        result = await v_in_session.scalar(stmt)
        return result or 0
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: v_in_i_sponsor_id})
        return 0
