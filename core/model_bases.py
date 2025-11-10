from datetime import datetime

from sqlalchemy import (
    Column,
    String,
    DateTime,
    BigInteger,
    Boolean,
    SmallInteger,
    Date
)
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase


class Table(AsyncAttrs, DeclarativeBase):
    """Класс для создания таблиц в бд через наследование"""
    def to_dict(self) -> dict:
        self.dict_obj = {}
        if self is None:
            return None
        for column in self.__table__.columns:
            if isinstance(column.type, (DateTime, Date)):
                self.dict_obj[column.name] = getattr(self, column.name).isoformat()
            else:
                self.dict_obj[column.name] = getattr(self, column.name)
        return self.dict_obj

    def __str__(self):
        return f"{self.__dict__}"


class UserTableBase(Table):
    __abstract__ = True

    id = Column(BigInteger, primary_key=True, autoincrement=True, index=True)
    i_user_id = Column(BigInteger, index=True)
    s_firstname = Column(String)
    s_lastname = Column(String)
    s_username = Column(String)
    s_language_code = Column(String)
    bool_is_premium = Column(Boolean, default=False)
    dt_dateupd = Column(DateTime, default=datetime.now)


class ClientTableBase(Table):
    __abstract__ = True

    id = Column(BigInteger, primary_key=True, autoincrement=True, index=True)
    i_user_id = Column(BigInteger, index=True)
    dt_dateupd = Column(DateTime, default=datetime.now)


class BotTableBase(Table):
    __abstract__ = True

    id = Column(BigInteger, primary_key=True, index=True, default=1)
    s_bot_token = Column(String, unique=True)
    l_admin_ids = Column(String, nullable=True)
    i_bug_report_chat = Column(BigInteger, nullable=True)
    bool_sending_active = Column(Boolean)


class BotMessageTableBase(Table):
    __abstract__ = True

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    i_order_number = Column(SmallInteger, default=1)
    s_name = Column(String)
    s_value = Column(String)
    s_description = Column(String)

