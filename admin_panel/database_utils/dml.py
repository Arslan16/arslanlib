import asyncpg

from typing import Any
from sqlalchemy import insert, select, update, delete, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Insert, Select, Update, Delete
from sqlalchemy.exc import (
    SQLAlchemyError,
    OperationalError,
    IntegrityError,
    DBAPIError
)

from ...models import Table
from ...custom_logger import write_log_error


async def get_total_count(
    v_in_table: Table,
    v_in_session: AsyncSession
) -> int:
    try:
        async with v_in_session.begin():
            stmt = select(func.count()).select_from(v_in_table)
            total_count = await v_in_session.scalar(stmt)
            return total_count
    except OperationalError as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return 0

    except SQLAlchemyError as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return 0

    except AttributeError as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return 0

    except Exception as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return 0


async def get_all_rows_from_table(
    v_in_table: Table,
    v_in_session: AsyncSession
) -> list[dict[str, Any]]:
    """
    Извлекает все строки из указанной таблицы базы данных.

    Функция:
    - Определяет все столбцы таблицы через её модель (`table.__table__.columns`);
    - Выполняет асинхронный запрос к базе данных для получения всех записей;
    - Логирует ошибки и возвращает пустой список при исключениях.

    Args:
        v_in_table (Table): Модель SQLAlchemy, представляющая таблицу базы данных.
        v_in_session (AsyncSession): Асинхронная сессия SQLAlchemy для работы с базой данных.

    Returns:
        list(dict[str, Any]): Список словарей, где ключ = имя столбца, значение = значение столбца.
        Пустой список, если таблица пуста или произошла ошибка.
    """
    try:
        async with v_in_session.begin():
            stmt: Select = select(*v_in_table.__table__.columns)
            result = await v_in_session.execute(stmt)
            return [dict(res) for res in result.mappings().all()]
    except OperationalError as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return []

    except SQLAlchemyError as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return []

    except AttributeError as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return []

    except Exception as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return []


async def get_rows_in_range(
    v_in_table: Table,
    v_in_i_start_row: int,
    v_in_i_per_page: int,
    v_in_session: AsyncSession
) -> list[dict[str, Any]]:
    """
    Извлекает все строки из указанной таблицы базы данных в требуемом диапазоне.

    Функция:
    - Определяет все столбцы таблицы через её модель (`table.__table__.columns`);
    - Выполняет асинхронный запрос к базе данных для получения всех записей;
    - Логирует ошибки и возвращает пустой список при исключениях.

    Args:
        v_in_table (Table): Модель SQLAlchemy, представляющая таблицу базы данных.
        v_in_i_start_row (int): позиция с которой начинается отсчет(невключительно) (offset)
        v_in_i_per_page (int): сколько будет извлечено записей (limit)
        v_in_session (AsyncSession): Асинхронная сессия SQLAlchemy для работы с базой данных.

    Returns:
        list(dict[str, Any]): Список словарей, где ключ = имя столбца, значение = значение столбца.
        Пустой список, если таблица пуста или произошла ошибка.
    """
    try:
        async with v_in_session.begin():
            stmt: Select = select(
                    *v_in_table.__table__.columns
                ).order_by(
                    desc(v_in_table.id)
                ).offset(
                    v_in_i_start_row
                ).limit(
                    v_in_i_per_page
            )
            result = await v_in_session.execute(stmt)
            return [dict(res) for res in result.mappings().all()]
    except OperationalError as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return []

    except SQLAlchemyError as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return []

    except AttributeError as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return []

    except Exception as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return []


async def get_full_row_for_admin(
    v_in_i_row_id: int,
    v_in_table: Table,
    v_in_session: AsyncSession
) -> dict[str, str | int | bool]:
    """
    Извлекает полную информацию о конкретной записи из таблицы по её ID для редактирования в админ-панели.

    Функция:
    - Определяет все столбцы таблицы через её модель (`table.__table__.columns`);
    - Выполняет асинхронный запрос к базе данных для получения записи с указанным `row_id`;
    - Возвращает словарь с ключами = именам столбцов и значениями = содержимому ячеек;
    - Логирует ошибки и возвращает пустой словарь при исключениях или если запись не найдена.

    Args:
        v_in_row_id (int): Идентификатор записи в таблице.
        v_in_table (Table): Модель SQLAlchemy, представляющая таблицу базы данных.
        v_in_session (AsyncSession): Асинхронная сессия SQLAlchemy для работы с базой данных.

    Returns:
        dict ([str, str | int]): Словарь с полной информацией о записи.
        Пустой словарь, если запись не найдена или произошла ошибка.
    """
    try:
        async with v_in_session.begin():
            stmt: Select = select(
                    *v_in_table.__table__.columns
                ).where(v_in_table.id == v_in_i_row_id
            )
            result = await v_in_session.execute(stmt)
            return dict(result.mappings().first())
    except OperationalError as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__, "row_id": v_in_i_row_id})
        return {}

    except SQLAlchemyError as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__, "row_id": v_in_i_row_id})
        return {}

    except AttributeError as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__, "row_id": v_in_i_row_id})
        return {}

    except Exception as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__, "row_id": v_in_i_row_id})
        return {}


async def update_row(
    v_in_i_row_id: int,
    v_in_table: Table,
    v_in_dict_data: dict[str, str | int | bool],
    v_in_session: AsyncSession
) -> bool | str:
    """
    Обновляет запись в таблице по её ID с переданными данными.

    Функция:
    - Формирует асинхронный SQL-запрос на обновление значений столбцов;
    - Выполняет обновление записи с указанным `row_id`;
    - Коммитит изменения в базу данных;
    - Логирует ошибки и возвращает текст ошибки при неудаче.

    Args:
        v_in_row_id (int): Идентификатор обновляемой записи.
        v_in_table (Table): Модель SQLAlchemy, представляющая таблицу базы данных.
        v_in_data (dict ([str, str | int])): Словарь с данными для обновления. Ключ = имя столбца, значение = новое значение.
        v_in_session (AsyncSession): Асинхронная сессия SQLAlchemy для работы с БД.

    Returns:
        bool | str: True, если обновление прошло успешно; иначе строка с текстом ошибки.
    """
    try:
        async with v_in_session.begin():
            stmt: Update = update(v_in_table).values(**v_in_dict_data).where(v_in_table.id == v_in_i_row_id)
            await v_in_session.execute(stmt)
            return True
    except IntegrityError as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__, "row_id": v_in_i_row_id, "data": v_in_dict_data})
        return str(exc)

    except OperationalError as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__, "row_id": v_in_i_row_id, "data": v_in_dict_data})
        return str(exc)

    except SQLAlchemyError as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__, "row_id": v_in_i_row_id, "data": v_in_dict_data})
        return str(exc)

    except Exception as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__, "row_id": v_in_i_row_id, "data": v_in_dict_data})
        return str(exc)


async def create_row(
    v_in_table: Table,
    v_in_dict_data: dict[str, str | int | bool],
    v_in_session: AsyncSession
) -> int | str:
    """
    Создает новую запись в указанной таблице с переданными данными.

    Функция:
    - Формирует объект таблицы с переданными значениями столбцов;
    - Добавляет объект в сессию и коммитит изменения в базу данных;
    - Обновляет объект, чтобы получить его ID после вставки;
    - Логирует ошибки и возвращает текст ошибки при неудаче.

    Args:
        v_in_table (Table): Модель SQLAlchemy, представляющая таблицу базы данных.
        v_in_data (dict ([str, Any])): Словарь с данными для новой записи. Ключ = имя столбца, значение = значение.
        v_in_session (AsyncSession): Асинхронная сессия SQLAlchemy для работы с БД.

    Returns:
        result (int | str): ID созданной записи, если вставка успешна; иначе строка с текстом ошибки.
    """
    try:
        async with v_in_session.begin():
            stmt: Insert = insert(v_in_table).values(**v_in_dict_data).returning(v_in_table.id)
            res: int = await v_in_session.scalar(stmt)
            v_in_dict_data["id"] = res
            return res
    except (IntegrityError, asyncpg.exceptions.UniqueViolationError) as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__, "data": v_in_dict_data})
        return str(exc)

    except (OperationalError, DBAPIError) as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__, "data": v_in_dict_data})
        return str(exc)

    except SQLAlchemyError as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__, "data": v_in_dict_data})
        return str(exc)

    except TypeError as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__, "data": v_in_dict_data})
        return str(exc)

    except Exception as exc:
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__, "data": v_in_dict_data})
        return str(exc)


async def delete_row(
    v_in_row_id: int,
    v_in_table: Table,
    v_in_session: AsyncSession
) -> bool | str:
    """
    Удаляет запись из указанной таблицы по её ID.

    Функция:
    - Формирует запрос на удаление записи с заданным row_id;
    - Выполняет запрос и коммитит изменения в базу данных;
    - Логирует ошибки и возвращает текст ошибки при неудаче.

    Args:
        v_in_row_id (int): ID записи, которую нужно удалить.
        v_in_table (Table): Модель SQLAlchemy, представляющая таблицу базы данных.
        v_in_session (AsyncSession): Асинхронная сессия SQLAlchemy для работы с БД.

    Returns:
        bool | str: True при успешном удалении; иначе строка с текстом ошибки.
    """
    try:
        async with v_in_session.begin():
            stmt: Delete = delete(v_in_table).where(v_in_table.id == v_in_row_id)
            await v_in_session.execute(stmt)
            return True
    except (IntegrityError, asyncpg.exceptions.UniqueViolationError) as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return str(exc)

    except (OperationalError, DBAPIError) as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return str(exc)

    except SQLAlchemyError as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return str(exc)

    except TypeError as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return str(exc)

    except Exception as exc:
        await v_in_session.rollback()
        await write_log_error(exc, {"__tablename__": v_in_table.__tablename__})
        return str(exc)
