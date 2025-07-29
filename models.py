import sqlparse
import inspect
from datetime import datetime
from sqlalchemy import Column, String, JSON, DateTime, BigInteger, Boolean, SmallInteger, Date, Time, Integer
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase, DeclarativeMeta
from sqlalchemy.dialects import postgresql
from typing import TypeVar, Generic, Any, Optional
from loguru import logger


def debug_compile_sql_queries(v_in_query) -> None:
    try:
        s_sql_text = v_in_query.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})
        logger.debug(\
        f"\n---------------------------------------------------------------------------" + \
        f"\n{sqlparse.format(str(s_sql_text), reindent=True, keyword_case="upper")}" +  \
        f"\n---------------------------------------------------------------------------\n"
        )
        return None
    except Exception as exc:
        logger.error(f"debug_compile_sql_queries : {exc}")
        return None


class Table(AsyncAttrs, DeclarativeBase):
    """Класс для создания таблиц в бд через наследование"""
    def to_dict(self) -> dict:
        self.dict_obj = dict()
        if self is None:
            return None
        for column in self.__table__.columns:
            if isinstance(column.type, DateTime):
                self.dict_obj[column.name] = getattr(self, column.name).isoformat()
            else:
                self.dict_obj[column.name] = getattr(self, column.name)
        return self.dict_obj
    
    def __str__(self):
        return f"{self.__dict__}"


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
        dict_obj = {
            k: v.isoformat() if isinstance(v, datetime) else v
            for k, v in self.__dict__.items()
        }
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


class UserTable(Table):
    __abstract__ = True
    
    id = Column(BigInteger, primary_key=True, autoincrement=True, index=True)
    i_user_id = Column(BigInteger, index=True)
    s_firstname = Column(String)
    s_lastname = Column(String)
    s_username = Column(String)
    s_language_code = Column(String)
    bool_is_premium = Column(Boolean, default=False)
    dt_dateupd = Column(DateTime, default=datetime.now)


class ClientTable(Table):
    __abstract__ = True

    id = Column(BigInteger, primary_key=True, autoincrement=True, index=True)
    i_user_id = Column(BigInteger, index=True)
    dt_dateupd = Column(DateTime, default=datetime.now)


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


class BotTable(Table):
    __tablename__ = "t_bots"

    id = Column(BigInteger, primary_key=True, index=True, default=1)
    s_bot_token = Column(String, unique=True)
    l_admin_ids = Column(postgresql.ARRAY(BigInteger), nullable=True, default=[])
    i_bug_report_chat = Column(BigInteger, nullable=True)
    bool_sending_active = Column(Boolean)


class BotMessageTable(Table):
    __tablename__ = "t_bot_messages"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    i_order_number = Column(SmallInteger)
    s_name = Column(String)
    s_value = Column(String)
    s_description = Column(String)


class ReferalTable(Table):
    __tablename__ = "t_referals"
    id = Column(BigInteger, primary_key=True, autoincrement=True, index=True)
    i_sponsor_id = Column(BigInteger)
    i_referal_id = Column(BigInteger)
    dt_dateupd = Column(DateTime, default=datetime.now)
