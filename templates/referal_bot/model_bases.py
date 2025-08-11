from sqlalchemy import Column, BigInteger
from sqlalchemy.dialects.postgresql import ARRAY

from ...models import Table


class ClientTableReferalBase(Table):
    __abstract__ = True

    i_balance = Column(BigInteger)


class BotTableReferalBase(Table):
    __abstract__ = True
    
    l_money_ids = Column(ARRAY(BigInteger))


class ReferalTableBase(Table):
    __abstract__ = True

    id = Column(BigInteger)
    i_referal_id = Column(BigInteger)
    i_sponsor_id = Column(BigInteger)
    dt_dateupd = Column(BigInteger)
