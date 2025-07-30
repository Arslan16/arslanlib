from datetime import datetime
from sqlalchemy import Column, String, JSON, DateTime, BigInteger, Boolean, SmallInteger, Date, Time, Integer
from sqlalchemy.dialects import postgresql

from .models import Table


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
    l_admin_ids = Column(postgresql.ARRAY(BigInteger), nullable=True, default=[])
    i_bug_report_chat = Column(BigInteger, nullable=True)
    bool_sending_active = Column(Boolean)


class BotMessageTable(Table):
    __abstract__ = True

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    i_order_number = Column(SmallInteger)
    s_name = Column(String)
    s_value = Column(String)
    s_description = Column(String)

