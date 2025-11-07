from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.exceptions import HTTPException
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from ..database_utils.dml import (
    create_row,
    delete_row,
    get_all_rows_from_table,
    get_full_row_for_admin,
    get_rows_in_range,
    get_total_count,
    update_row,
)
from ...models import Table
from ...model_registry import models_registrator

from ..utils import map_columns_to_table_types

from ..config import TEMPLATES
from ..dependencies import async_session_generator, get_current_user
from ..schemas import (
    CreateRowGetModalModel,
    CreateRowModel,
    DeleteRowModel,
    GetTableDataModel,
    GetTableRowModel,
    SaveRowModel,
)
from ..utils import save_data_to_excel


admin_rt = APIRouter(dependencies=[Depends(get_current_user)])
"Роутер отвечающий за обработку запросов для администратора"


@admin_rt.get("/")
async def index_get_handler(
    request: Request
):
    """
    Обрабатывает GET-запрос на стартовую страницу админ-панели и формирует HTML со списком таблиц.

    Функция:
    - Определяет доступные таблицы базы данных;
    - Передаёт данные в Jinja-шаблон для формирования HTML-страницы с перечнем таблиц.

    Args:
        request (Request): Текущий HTTP-запрос (FastAPI).

    Returns:
        TemplateResponse: HTML-страница админ-панели со списком таблиц базы данных (`tables`),
                            где ключи — читаемые названия таблиц,
                            а значения — их имена в базе данных.
    """
    return TEMPLATES.TemplateResponse(
        request,
        "index.html",
        {
            "tables": models_registrator.russian_tablenames
        }
    )


@admin_rt.post("/get_table_data")
async def get_table_data(
    request: Request,
    data: GetTableDataModel,
    session: AsyncSession = Depends(async_session_generator)
):
    """
    Обрабатывает POST-запрос на получение данных таблицы из базы и отрисовку их в HTML-шаблоне.

    Функция:
    - Определяет модель таблицы по её имени (`data.tablename`);
    - Извлекает все записи из этой таблицы в виде списка словарей;
    - Передаёт данные в Jinja-шаблон для формирования HTML-фрагмента с таблицей.

    Args:
        request (Request): Текущий HTTP-запрос (FastAPI).
        data (GetTableDataModel): Pydantic-модель с именем таблицы.
        session (AsyncSession): Асинхронная сессия SQLAlchemy для работы с БД.

    Returns:
        TemplateResponse: HTML-страница (или часть страницы) с таблицей, включающей:
            - название таблицы;
            - список названий колонок;
            - словарь русских описаний полей (`descriptions`);
            - строки данных в формате list[dict].
    """
    table: Table | None = getattr(models_registrator, data.tablename)
    "Модель таблицы базы данных извлеченная по ее названию"
    if table is not None:
        total = await get_total_count(table, session)
        total = int(total) if total != None else 1
        if total != 0:
            pages_total = -(total // - data.per_page - 1)
        else:
            pages_total = 1
        if total <= 1:
            pages_total = 1
        i_offset: int = data.page * data.per_page - data.per_page - 1
        rows: list[dict[str, Any]] = await get_rows_in_range(
            v_in_table=table,
            v_in_i_start_row=i_offset if i_offset > 0 else 0,
            v_in_i_per_page=data.per_page,
            v_in_session=session,
        )
        """Список словарей отражающих запись в базе данных по принципу
        ключ:столбец значение:значение столбца"""
        logger.debug(f"\n\n{'\n'.join(map(str, rows))}")
        return TEMPLATES.TemplateResponse(
            request, "table.html",
            {
                "tablename": data.tablename,
                "columns": [column.name for column in table.__table__.columns],
                "descriptions": models_registrator.russian_field_names,
                "rows": rows,
                "per_page": data.per_page,
                "total": pages_total,
                "current_page": data.page,
                "current_per_page": data.per_page
            }
        )


@admin_rt.post("/get_table_row")
async def get_table_row_post_handler(
    request: Request,
    data: GetTableRowModel,
    session: AsyncSession = Depends(async_session_generator)
):
    """
    Обрабатывает POST-запрос на получение данных конкретной строки таблицы
    и формирование модального окна для редактирования.

    Функция:
    - Определяет модель таблицы по её имени (`data.tablename`);
    - Извлекает запись из базы данных по её идентификатору (`data.id`);
    - Передаёт данные в Jinja-шаблон для отрисовки HTML-модального окна с подробной информацией.

    Args:
        request (Request): Текущий HTTP-запрос (FastAPI).
        data (GetTableRowModel): Pydantic-модель с именем таблицы и идентификатором записи.
        session (AsyncSession): Асинхронная сессия SQLAlchemy для работы с БД.

    Returns:
        TemplateResponse: HTML-фрагмент модального окна с:
            - идентификатором записи;
            - данными строки в формате dict;
            - словарём русских описаний полей (`descriptions`);
            - списком колонок для отображения.
    """
    table: Table | None = getattr(models_registrator, data.tablename)
    "Модель таблицы базы данных извлеченная по ее названию"

    if table is not None:
        row_info: dict[str, Any] = await get_full_row_for_admin(
            v_in_i_row_id=data.id,
            v_in_table=table,
            v_in_session=session
        )
        """Информация о конкретной карточке извлеченной по ее ид,
        содержащая полуню информацию о ней для редактирования админом"""

        logger.debug(f"{row_info=}")
        return TEMPLATES.TemplateResponse(
            request,
            "/modal_save.html",
            {
                "row_id": data.id,
                "row_info": row_info,
                "descriptions": models_registrator.russian_field_names,
                "columns": row_info.keys()
            }
        )


@admin_rt.post("/save_row")
async def save_row_post_handler(
    data: SaveRowModel,
    session: AsyncSession = Depends(async_session_generator)
):
    """
    Обрабатывает POST-запрос на сохранение (обновление) данных конкретной строки таблицы.

    Функция:
    - Определяет модель таблицы по её имени (`data.tablename`);
    - Приводит данные к типам, соответствующим столбцам таблицы;
    - Обновляет запись в базе данных по её идентификатору (`data.id`);
    - Возвращает результат операции в формате JSON.

    Args:
        data (SaveRowModel): Модель с именем таблицы, идентификатором строки и словарём новых данных.
        session (AsyncSession): Асинхронная сессия SQLAlchemy для работы с БД.

    Returns:
        JSONResponse:
            - `{"ok": True}` с кодом 200 при успешном обновлении;
            - `{"ok": False, "error": str}` с кодом 500 при ошибке обновления.
    """
    table: Table | None = getattr(models_registrator, data.tablename)
    "Модель таблицы базы данных извлеченная по ее названию"
    if table is not None:
        normalized_data: dict[str, Any] = map_columns_to_table_types(
            table=table,
            data=data.data
        )

        update_res: bool | str = await update_row(
            v_in_i_row_id=data.id,
            v_in_table=table,
            v_in_dict_data=normalized_data,
            v_in_session=session
        )
        if update_res is True:
            return JSONResponse(
                {
                    "ok": True
                },
                status_code=200
            )
        else:
            return JSONResponse(
                {
                    "ok": False,
                    "error": update_res
                },
                status_code=500
            )


@admin_rt.post("/get_modal_to_create_row")
async def create_row_get_handler(
    request: Request,
    data: CreateRowGetModalModel
):
    """
    Обрабатывает POST-запрос на получение HTML-шаблона модального окна для создания новой записи в таблице.

    Функция:
    - Определяет модель таблицы по её имени (`data.tablename`);
    - Извлекает список колонок таблицы;
    - Передаёт данные в Jinja-шаблон для формирования модального окна с полями для ввода новых данных.

    Args:
        request (Request): Текущий HTTP-запрос (FastAPI).
        data (CreateRowGetModalModel): Pydantic-модель с именем таблицы.

    Returns:
        TemplateResponse: HTML-фрагмент модального окна с:
            - полями ввода для каждой колонки таблицы;
            - словарём русских описаний полей (`descriptions`);
            - список названий колонок (`columns`).
    """

    table: Table | None = getattr(models_registrator, data.tablename)
    "Модель таблицы базы данных извлеченная по ее названию"
    if table is not None:
        columns: list[str] = [column.name for column in table.__table__.columns]
        "Список названий столбцов таблицы"
        logger.debug(f"{columns=}")
        return TEMPLATES.TemplateResponse(
            request,
            "modal_create.html",
            {
                "descriptions": models_registrator.russian_field_names,
                "columns": columns
            }
        )


@admin_rt.post("/create_row")
async def create_row_post_handler(
    data: CreateRowModel,
    session: AsyncSession = Depends(async_session_generator)
):
    """
    Обрабатывает POST-запрос на создание новой записи в указанной таблице.

    Функция:
    - Определяет модель таблицы по её имени (`data.tablename`);
    - Преобразует переданные данные к типам столбцов таблицы;
    - Создаёт новую запись в базе данных;
    - Возвращает JSON-ответ с результатом операции.

    Args:
        data (CreateRowModel): Pydantic-модель с именем таблицы и данными новой записи.
        session (AsyncSession): Асинхронная сессия SQLAlchemy для работы с БД.

    Returns:
        JSONResponse: Объект JSON с результатом создания записи:
            - `{"ok": True, "id": new_id}` — если запись успешно создана;
            - `{"ok": False, "error": error_message}` — если произошла ошибка.
    """
    table: Table | None = getattr(models_registrator, data.tablename)
    "Модель таблицы базы данных извлеченная по ее названию"
    if table is not None:
        normalized_data: dict[str, Any] = map_columns_to_table_types(
            table=table,
            data=data.data
        )
        "Приведенные к нужным типам данные, отражающие новую запись в бд"

        new_id: int | str = await create_row(
            v_in_table=table,
            v_in_dict_data=normalized_data,
            v_in_session=session
        )

        if isinstance(new_id, int):
            return JSONResponse(
                {
                    "ok": True,
                    "id": new_id
                },
                200
            )
        else:
            return JSONResponse(
                {
                    "ok": False,
                    "error": new_id
                },
                500
            )


@admin_rt.post("/delete_row")
async def delete_row_post_handler(
    data: DeleteRowModel,
    session: AsyncSession = Depends(async_session_generator)
):
    """
    Обрабатывает POST-запрос на удаление записи из указанной таблицы.

    Функция:
    - Определяет модель таблицы по её имени (`data.tablename`);
    - Удаляет запись с указанным идентификатором (`data.id`) из базы данных;
    - Возвращает JSON-ответ с результатом операции.

    Args:
        data (DeleteRowModel): Pydantic-модель с именем таблицы и ID записи для удаления.
        session (AsyncSession): Асинхронная сессия SQLAlchemy для работы с БД.

    Returns:
        JSONResponse: Объект JSON с результатом удаления:
            - `{"ok": True}` — если запись успешно удалена;
            - `{"ok": False, "error": error_message}` — если произошла ошибка.
    """
    table: Table | None = getattr(models_registrator, data.tablename)
    "Модель таблицы базы данных извлеченная по ее названию"
    if table is not None:
        del_res: bool = await delete_row(data.id, table, session)
        "Результат удаление столбца"
        if del_res is True:
            return JSONResponse(
                {
                    "ok": True
                },
                200
            )
        else:
            return JSONResponse(
                {
                    "ok": False,
                    "error": del_res
                },
                500
            )


@admin_rt.post("/excel_export")
async def download_table(
    data: GetTableDataModel,
    session: AsyncSession = Depends(async_session_generator)
):
    table: Table | None = getattr(models_registrator, data.tablename)
    "Модель таблицы базы данных извлеченная по ее названию"
    if table is not None:
        l_table_data = await get_all_rows_from_table(table, session)
        save_data_to_excel(table, l_table_data, f"{data.tablename}.xlsx")
        return FileResponse(f"{data.tablename}.xlsx")
    raise HTTPException(400, "Неизвестная таблица")
