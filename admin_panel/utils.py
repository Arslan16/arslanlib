import jwt.exceptions
import openpyxl
import re
import jwt
import openpyxl.worksheet
import openpyxl.worksheet.worksheet

from fastapi.exceptions import HTTPException
from datetime import datetime, timedelta
from openpyxl.styles import Alignment
from typing import Any
from loguru import logger
from sqlalchemy import (
    BigInteger,
    SmallInteger,
    String,
    Float,
    Integer,
    DateTime,
    Boolean,
    ARRAY
)

from ..models import Table, models_registrator
from .init_settings import AdminPanelProjectSettings


def map_columns_to_table_types(table: Table, data: dict[str, str]) -> dict[str, Any]:
    """
    Валидирует и приводит данные к типам столбцов таблицы SQLAlchemy.

    Функция:
    - Заменяет русские ключи в словаре на оригинальные имена столбцов;
    - Приводит значения к типам столбцов таблицы (например, `String` -> str, `BigInteger` -> int);
    - Присваивает None для пустых или отсутствующих значений;
    - Логирует ошибки при некорректных данных.

    Args:
        table (Table): Модель SQLAlchemy, представляющая таблицу базы данных.
        data (dict ([str, str])): ключ = имя столбца, значение = строковое представление значения.

    Returns:
        dict ([str, Any]): Словарь с данными, приведёнными к типам столбцов таблицы.
    """
    try:
        clear_result: dict = {}
        "Итоговый словарь с нужными типами данных и столбцами(ключами) и значениями"
        data = { models_registrator.reverse_russian_field_names.get(key, key) : data[key] for key in data}
        "Словарь отражающий запись в таблице, но уже с оригинальным названием столбца на английском"

        for column in table.__table__.columns:
            if data.get(column.name):
                if str(data[column.name]).lower() in ("", "null", "none"):
                    clear_result[column.name] = None
                elif isinstance(column.type, String):
                    clear_result[column.name] = str(data[column.name])
                elif isinstance(column.type, (BigInteger, Integer, SmallInteger)):
                    clear_result[column.name] = int(data[column.name])
                elif isinstance(column.type, Float):
                    clear_result[column.name] = float(data[column.name])
                elif isinstance(column.type, DateTime):
                    if '-' in data[column.name]:
                        clear_result[column.name] = datetime.strptime(data[column.name], '%Y-%m-%d %H:%M:%S.%f')
                    else:
                        clear_result[column.name] = datetime.strptime(data[column.name], '%d.%m.%Y %H:%M:%S.%f')
                elif isinstance(column.type, Boolean):
                    if data[column.name] == "True":
                        clear_result[column.name] = True
                    elif data[column.name] == "False":
                        clear_result[column.name] = False
                    else:
                        raise ValueError(f"Значение в столбце {column.name} должно быть либо 'True' либо 'False'")
                elif isinstance(column.type, ARRAY) and isinstance(column.type.item_type, BigInteger):
                    # Если value уже список (например, из JSON), просто приводим каждый элемент
                    if isinstance(data[column.name], (list, tuple)):
                        clear_result[column.name] = [int(v) for v in data[column.name]]
                    else:
                        # Если пришла строка вида "1234,5678" или "{1234,5678}", убираем фигурные скобки и разбиваем по запятой
                        s = data[column.name].strip('{}').strip('[]')
                        clear_result[column.name] = [int(elem) for elem in s.split(',') if elem != '']
                # можно добавить и остальные проверки на тип столбца и соответственное приведение к типу
                # Используются только BigInteger и String т.к. только они представлены в текущих таблицах бд
        return clear_result
    except Exception as exc:
        logger.error(exc)


def auto_adjust_column_width(
    ws: openpyxl.worksheet.worksheet.Worksheet
):
    """
    Автоматически подбирает ширину столбцов Excel-листа на основе максимальной длины содержимого ячеек.

    Функция:
        - Игнорирует объединённые ячейки (MergedCell).
        - Центрирует текст по горизонтали и вертикали в каждой ячейке.
        - Добавляет небольшой запас к вычисленной ширине для улучшения читаемости.

    Args:
        ws (openpyxl.worksheet.worksheet.Worksheet): Рабочий лист Excel, в котором требуется подстроить ширину столбцов.
    """
    for column in ws.columns:
        max_length = 0
        columns = [cell for cell in column if not isinstance(cell, openpyxl.cell.cell.MergedCell)]
        for cell in columns:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(cell.value)
                cell.alignment = Alignment(horizontal='center', vertical='center')
            except Exception as e:
                logger.debug(e)
        adjusted_width = (max_length + 2) * 1.2
        # Переводим индекс столбца в буквы для установки ширины
        column_index = openpyxl.utils.column_index_from_string(column[0].column_letter) if column else 1
        col_letter = openpyxl.utils.get_column_letter(column_index)
        ws.column_dimensions[col_letter].width = adjusted_width


def save_data_to_excel(
    v_in_model: Table,
    v_in_dict_tuples: dict,
    v_in_filepath: str
):
    """
    Сохраняет данные из словарей в Excel-файл с автоматическим определением ширины столбцов.

    Функция
        - Формирует заголовки из имён колонок модели, с переводом на русский язык при наличии в `russian_field_names`.
        - Все значения выравниваются и масштабируются по содержимому с помощью `auto_adjust_column_width()`.
        - Использует `openpyxl` для генерации и сохранения файла.

    Args:
        v_in_model (Table): SQLAlchemy-модель, используемая для получения списка колонок и их имён.
        v_in_dict_tuples (dict): Список словарей (или кортежей), содержащих данные для записи в таблицу.
        v_in_filepath (str): Путь, по которому будет сохранён Excel-файл.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"{v_in_model.__tablename__}"
    columns = [column.name for column in v_in_model.__table__.columns]
    # Переводим на русский если есть перевод :
    list_translated_columns = [
        old_name if models_registrator.russian_field_names.get(old_name, None) is None\
                 else models_registrator.russian_field_names.get(old_name, None) for old_name in columns
    ]
    # Заголовки
    ws.append(list_translated_columns)
    # Заполнение данными
    for tpl in v_in_dict_tuples:
        ws.append([
            tpl[column] for column in tpl
        ])
    # Выравнивание длинны ячеек по содержимому
    auto_adjust_column_width(ws)
    # Сохранение в файл
    wb.save(v_in_filepath)


def is_email_correct(
    v_in_s_email: str,
    v_in_i_min_lenght: int = 10,
    v_in_i_max_lenght: int = 320
) -> bool | str:
    """
    Проверяет валидность email — без кириллицы, эмодзи и коротких доменов.

    Args:
        v_in_s_email (str): email для проверки
        v_in_i_min_lenght (int): Минимальная длина - по умолчанию 10 символов,
        v_in_i_max_lenght (int): Максимальная длина - по умолчанию 320 символов по RFC
    Returns:
        result (bool | str): True если email валиден, иначе причина, почему не валиден
    """
    email_regex = re.compile(
        r"^(?!.*\.\.)"                 # запрет двойных точек
        r"[A-Za-z0-9._%+-]{2,64}"      # локальная часть (только латиница и базовые символы)
        r"@"
        r"(?:[A-Za-z0-9-]{2,63}\.)+"   # домен (одна или более точек)
        r"[A-Za-z]{2,10}$"             # доменная зона (только латиница)
    )
    if isinstance(v_in_s_email, str)\
       or len(v_in_s_email) > v_in_i_max_lenght\
       or len(v_in_s_email) < v_in_i_min_lenght:  # RFC ограничение
        return f"Длина email должна быть более {v_in_i_min_lenght} и менее {v_in_i_max_lenght} символов"
    if re.search(r"[^\x00-\x7F]", v_in_s_email):  # не-ASCII символы
        return "Email может быть написан только английскими буквами"
    if bool(email_regex.match(v_in_s_email)):
        return True
    return "Не корректный email"


def is_password_correct(
    v_in_s_password: str,
    v_in_i_min_lenght: int = 5,
    v_in_i_max_lenght: int = 30
) -> bool:
    """
    Проверяет валидность пароля — без кириллицы, Длиннее 5 символов.

    Args:
        v_in_s_password (str): пароль для проверки
        v_in_i_min_lenght (int): минимальная длина пароля (По умолчанию - 5)
        v_in_i_max_lenght (int): Максимальная длина - по умолчанию 30 символов

    Returns:
        result (bool | str): True если пароль валиден, иначе причина, почему не валиден
    """
    if re.search(r"[^\x00-\x7F]", v_in_s_password):  # не-ASCII символы
        return "Пароль может содержать только английские буквы"
    if isinstance(v_in_s_password, str)\
       and len(v_in_s_password) < v_in_i_min_lenght\
       or len(v_in_s_password) < v_in_i_max_lenght:
        return f"Длина пароля должна быть более {v_in_i_min_lenght} и менее {v_in_i_max_lenght} символов"
    return True


def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    expire = datetime.now() + (expires_delta or timedelta(minutes=300))
    to_encode.update({"exp": int(expire.timestamp())})
    jwt_obj = jwt.JWT()
    jwk_obj = jwt.jwk.OctetJWK(AdminPanelProjectSettings.JWT_SECRET.encode())
    return jwt_obj.encode(to_encode, jwk_obj, alg="HS256")


def decode_access_token(token: str):
    """
    Дешифрует JWT токен, созданный функцией create_access_token
    
    Args:
        token (str): JWT токен
        
    Returns:
        dict: Полезная нагрузка токена
        
    Raises:
        HTTPException: Если токен невалидный или просроченный
    """
    try:
        # Декодируем токен с использованием того же секрета
        jwt_obj = jwt.JWT()
        jwk_obj = jwt.jwk.OctetJWK(AdminPanelProjectSettings.JWT_SECRET.encode())
        payload = jwt_obj.decode(token, jwk_obj, algorithms=["HS256"])
        
        # Проверяем expiration time
        exp_timestamp = payload.get("exp")
        if exp_timestamp is None:
            raise jwt.exceptions.JWTException("Missing expiration time")
            
        # Проверяем не просрочен ли токен
        exp_datetime = datetime.fromtimestamp(exp_timestamp)
        if datetime.now() > exp_datetime:
            raise jwt.exceptions.JWTException("Token expired")
            
        return payload
        
    except jwt.exceptions.JWTException as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid token")
