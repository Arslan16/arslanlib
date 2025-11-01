import sqlparse
import inspect
import re

from datetime import datetime, date

from sqlalchemy import Column, String, JSON, DateTime, BigInteger
from sqlalchemy.dialects import postgresql
from typing import Any
from loguru import logger

from .model_bases import Table
from .model_registry import models_registrator


def debug_compile_sql_queries(v_in_query) -> None:
    try:
        s_sql_text = v_in_query.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})
        logger.debug(\
        "\n---------------------------------------------------------------------------" + \
        f"\n{sqlparse.format(str(s_sql_text), reindent=True, keyword_case='upper')}" +  \
        "\n---------------------------------------------------------------------------\n"
        )
        return None
    except Exception as exc:
        logger.error(f"debug_compile_sql_queries : {exc}")
        return None


class ConvertedModelData:
    """
    Отвязанная (detached) поверхностная копия ORM-инстанса типа T.
    Если scalar_result is None, внутри копирования полей не происходит,
    но вы можете задать любые атрибуты через overrides.
    """
    __table__: Table
    __tablename__: str

    def __init__(self, scalar_result: Table | None = None, **overrides: Any) -> None:
        if scalar_result is not None:
            self.__table__ = scalar_result.__table__
            self.__tablename__ = scalar_result.__tablename__
            for col in self.__table__.columns:
                val = getattr(scalar_result, col.name)
                if isinstance(col.type, String) and isinstance(val, str):
                    val = val.replace("\\n", "\n")
                setattr(self, col.name, val)
        for k, v in overrides.items():
            setattr(self, k, v)

    def to_dict(self) -> dict:
        """
        Собирает dict из полей через __dict__, конвертирует datetime в isoformat().
        """
        dict_obj: dict = {}
        for k, v in self.__dict__.items():
            if isinstance(v, (datetime, date)):
                dict_obj[k] = v.isoformat()
            else:
                dict_obj[k] = v

        if "__table__" in dict_obj:
            dict_obj.pop("__table__")
        return dict_obj

    def __getattr__(self, name: str) -> Any:
        current_frame = inspect.currentframe()
        calling_frame = current_frame.f_back
        i_line_num = calling_frame.f_lineno
        s_file_name = calling_frame.f_code.co_filename.split("/")[-1]
        logger.error(f"{s_file_name}:{i_line_num} Атрибута {name!r} нет в ConvertedModelData")
        return None

    def __str__(self) -> str:
        return f"{self.__dict__!r}"

    @classmethod
    def from_dict(cls, v_in_dict: dict):
        obj = cls.__new__(cls)
        ISO_DT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?$")
        ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
        for k, v in v_in_dict.items():
            if isinstance(v, str):
                if ISO_DT_RE.match(v):
                    v = datetime.fromisoformat(v)
                elif ISO_DATE_RE.match(v):
                    v = date.fromisoformat(v)
            setattr(obj, k, v)
        return obj


@models_registrator.register
class LogTable(Table):
    __tablename__ = "t_logs"

    id = Column(BigInteger, autoincrement=True, primary_key=True, index=True)
    s_msg = Column(String)
    s_module = Column(String)
    s_function = Column(String)
    json_data = Column(JSON)
    s_type = Column(String)
    dt_dateupd = Column(DateTime, default=datetime.now)


@models_registrator.register
class DisallowedUserTable(Table):
    __tablename__ = "t_disallowed_users"

    id = Column(BigInteger, primary_key=True, autoincrement=True, index=True)
    i_user_id = Column(BigInteger, index=True)
    s_username = Column(String)
    dt_dateupd = Column(DateTime, default=datetime.now)

tables: dict[str, Table] = {

}
"Словарь, который под именем таблицы __tablename__ содержит ссылку на ее класс"

models_registrator.setup_fileds_translations({
    "id": "ИД",
    "s_msg": "Сообщение",
    "s_module": "Модуль",
    "s_function": "Функция",
    "json_data": "Данные",
    "s_type": "Тип",
    "dt_dateupd": "Дата обновления",
    "i_user_id": "ИД пользователя",
    "s_username": "Юзернейм"
})
"Русские названия полей таблиц. Ключ - оригинальное название столбца. Значение - перевод на русский"

models_registrator.setup_tables_translations({
    "Логи": LogTable.__tablename__,
    "Заблокированные": DisallowedUserTable.__tablename__
})
"Определяет набор доступных таблиц на админ панели а также их перевод на русский. `Перевод : __tablename__`"

models_registrator.setup_reverse_russian_field_names()
