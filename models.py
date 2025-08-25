import sqlparse
import inspect
from datetime import datetime, date
from sqlalchemy import Column, String, JSON, DateTime, BigInteger, Boolean, SmallInteger, Date, Time, Integer
from sqlalchemy.orm import DeclarativeMeta
from sqlalchemy.dialects import postgresql
from typing import TypeVar, Generic, Any, Optional
from loguru import logger

from .model_bases import Table


def debug_compile_sql_queries(v_in_query) -> None:
    try:
        s_sql_text = v_in_query.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})
        logger.debug(\
        f"\n---------------------------------------------------------------------------" + \
        f"\n{sqlparse.format(str(s_sql_text), reindent=True, keyword_case='upper')}" +  \
        f"\n---------------------------------------------------------------------------\n"
        )
        return None
    except Exception as exc:
        logger.error(f"debug_compile_sql_queries : {exc}")
        return None


T = TypeVar("T", bound=DeclarativeMeta)
class ConvertedModelData(Generic[T]):
    """
    Отвязанная (detached) поверхностная копия ORM-инстанса типа T.
    Если scalar_result is None, внутри копирования полей не происходит,
    но вы можете задать любые атрибуты через overrides.
    """
    __table__: Table
    __tablename__: str

    def __init__(self, scalar_result: Optional[T] = None, **overrides: Any) -> None:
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
        dict_obj = dict()
        for k, v in self.__dict__.items():
            if isinstance(v, datetime):
                dict_obj[k] = v.isoformat()
            elif isinstance(v, date):
                dict_obj[k] = v.isoformat()
            else:
                dict_obj[k] = v
    
        if "__table__" in dict_obj.keys():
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


class LogTable(Table):
    __tablename__ = "t_logs"

    id = Column(BigInteger, autoincrement=True, primary_key=True, index=True)
    i_user_id = Column(BigInteger, index=True)
    s_msg =Column(String)
    s_module = Column(String)
    s_function = Column(String)
    json_data = Column(JSON)
    s_type = Column(String)
    dt_dateupd = Column(DateTime, default=datetime.now)


class DisallowedUserTable(Table):
    __tablename__ = "t_disallowed_users"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True, index=True)
    i_user_id = Column(BigInteger, index=True)
    s_username = Column(String)
    dt_dateupd = Column(DateTime, default=datetime.now)

