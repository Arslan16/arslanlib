from sqlalchemy import Column, BigInteger, Integer, String, DateTime
from datetime import datetime

from ...models import Table


class QuestionsTableBase(Table):
    __abstract__ = True
    
    id = Column(BigInteger, autoincrement=True, primary_key=True)
    s_text = Column(String)
    i_order_number = Column(Integer)


class AnswersTableBase(Table):
    __abstract__ = True
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    i_user_id = Column(BigInteger)
    s_question = Column(String)
    s_answer = Column(String)
    i_bot_id = Column(BigInteger, index=True)
    dt_dateupd = Column(DateTime, default=datetime.now)
