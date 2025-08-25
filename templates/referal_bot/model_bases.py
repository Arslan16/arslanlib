from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime
from sqlalchemy.dialects.postgresql import ARRAY

from ...models import Table
from ...model_bases import BotTableBase


class ClientTableReferalBase(Table):
    __abstract__ = True

    id = Column(BigInteger, autoincrement=True, primary_key=True)
    i_user_id = Column(BigInteger)
    s_username = Column(String)
    s_phone_number = Column(String)
    s_fio = Column(String)
    i_balance = Column(BigInteger)
    dt_dateupd = Column(DateTime, default=datetime.now)


class BotTableReferalBase(BotTableBase):
    __abstract__ = True
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    l_money_admin_ids = Column(String)


class ReferalTableBase(Table):
    __abstract__ = True

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    i_referal_id = Column(BigInteger)
    i_sponsor_id = Column(BigInteger)
    dt_dateupd = Column(BigInteger, default=datetime.now)


class RewardsTableBase(Table):
    __abstract__ = True
    
    id = Column(BigInteger, autoincrement=True, primary_key=True)
    i_reward = Column(BigInteger, unique=True)
    i_from_count_referals = Column(BigInteger, unique=True)
    i_to_count_referals = Column(BigInteger, unique=True)
