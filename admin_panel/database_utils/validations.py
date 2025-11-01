from sqlalchemy import select, exists
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import (
    SQLAlchemyError,
    OperationalError
)

from core.custom_logger import write_log_error
from core.models import AdminUsersTable


async def is_user_exists(
    v_in_s_login: str,
    v_in_session: AsyncSession
) -> bool:
    """
    Проверяет существует ли пользователь по его логину

    Args:
        v_in_s_login (str): Логин пользователя из таблицы `t_admin_panel_users`
        v_in_session (AsyncSession): Асинхронная сессия `sqlalchemy`

    Returns:
        result (bool): Существует пользователь или нет
    """
    try:
        async with v_in_session.begin():
            stmt = select(exists(AdminUsersTable)
                ).where(AdminUsersTable.s_email == v_in_s_login
            )
            result = await v_in_session.scalar(stmt)
            return result or False
    except OperationalError as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {"login": v_in_s_login})
        return False

    except SQLAlchemyError as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {"login": v_in_s_login})
        return False

    except AttributeError as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {"login": v_in_s_login})
        return False

    except Exception as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {"login": v_in_s_login})
        return False


async def is_user_password_correct(
    v_in_s_login: str,
    v_in_s_password: str,
    v_in_session: AsyncSession    
) -> bool:
    """
    Проверяет правильный ли пароль у пользователя по его логину и паролю

    Args:
        v_in_s_login (str): Логин пользователя из таблицы `t_admin_panel_users`
        v_in_s_password (str): Пароль пользователя из таблицы `t_admin_panel_users`
        v_in_session (AsyncSession): Асинхронная сессия `sqlalchemy`

    Returns:
        result (bool): Правильный пароль или нет
    """
    try:
        stmt = select(exists(AdminUsersTable)
               ).where(AdminUsersTable.s_email == v_in_s_login
               ).where(AdminUsersTable.s_password == v_in_s_password
        )
        result = await v_in_session.scalar(stmt)
        return result or False
    except OperationalError as exc:
        await write_log_error(exc, {"login": v_in_s_login, "password": v_in_s_password})
        return False

    except SQLAlchemyError as exc:
        await write_log_error(exc, {"login": v_in_s_login, "password": v_in_s_password})
        return False

    except AttributeError as exc:
        await write_log_error(exc, {"login": v_in_s_login, "password": v_in_s_password})
        return False

    except Exception as exc:
        await write_log_error(exc, {"login": v_in_s_login, "password": v_in_s_password})
        return False
