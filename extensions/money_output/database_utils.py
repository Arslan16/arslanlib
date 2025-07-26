from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession


from standart_library.custom_logger import *
from models import ClientTable
from standart_library.models import debug_compile_sql_queries


async def get_client_balance(v_in_i_user_id: int, v_in_session: AsyncSession) -> int:
    try: 
        stmt = select(ClientTable.i_balance).where(ClientTable.i_user_id == v_in_i_user_id)
        result = await v_in_session.scalar(stmt)
        return result or 0
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: v_in_i_user_id})
        return 0


async def update_client_balance(v_in_i_user_id: int, v_in_i_diff: int, v_in_session: AsyncSession) -> None:
    try:
        stmt = update(ClientTable).values(i_balance=ClientTable.i_balance + v_in_i_diff).where(ClientTable.i_user_id == v_in_i_user_id)
        debug_compile_sql_queries(stmt)
        await v_in_session.execute(stmt)
        await v_in_session.commit()
        await write_log_info("Баланс в t_clients успешно изменен!", {log_i_user_id: v_in_i_user_id, "v_in_i_diff": v_in_i_diff})
    except Exception as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {log_i_user_id: v_in_i_user_id, "v_in_i_diff": v_in_i_diff})

