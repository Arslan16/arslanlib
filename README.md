# Примеры использования
## Доработки которые нужно будет внести
1. Способ изменения параметров Midlleware. У антиспама секунды и др.
2. Сделать СУБД настраиваемой через .env
3. Добавить логирование использования библиотеки в сеть на венеру, чтобы получать данные об использовании библиотеки. Что за бот и при нажатии на /start
???? Пока не надо. 4. Добавить отключение библиотеки у пользователей

## Базовая настройка
```python
# Project admin.py
import sys
from pathlib import Path


def init_project_path():
    # Создание корректного пути к корню проекта чтобы импорты работали корректно
    root = Path(__file__).resolve().parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
```

```python
# Project main.py
import asyncio
import logging

from admin import init_project_path
from handlers import rt
from models import *
from standart_library import setup_base_project_settings, start_project


async def start():
    init_project_path()
    await setup_base_project_settings(
        v_in_l_admin_ids=[6611891635],
        v_in_i_bug_report_chat = -4216719767,
        v_in_logging_level = logging.INFO,
        v_in_bool_send_report_to_bug_report_chat = True
    )
    await start_project(v_in_bool_poling=True, rt, unknown_message_rt) # Перечень всех Router используемых в проекте


if __name__ == "__main__":
    asyncio.run(start())
```
### Функции доступные после применения `setup_base_project_settings`
1. мидлварь на антиспам
2. мидлварь на сессию с базой данных
3. мидлварь на проверку пользователей на наличие в ЧС
4. Отправка file_id в ответ на отправку боту медиа администратором бота
5. Выгрузка `t_users` на команду `/usr` для админов
6. Выгрузка `t_clients` на команду `/clients` для админов
7. Рассылка по `id` `/send_all start_id end_id text` для админов
8. Рассылка по календарю по команде `/dt_send_all` для админов
9. Добавление пользователя в ЧС по команде `/block user_id` и `/block @username` для админов
10. Удаление пользователя из ЧС по команде `/unblock user_id` и `/unblock @username` для админов
11. Режим администратора по команде `/admin` для админов
12. Получение ИД Чата по команде `/get_chat`


## Пример .env в корне проекта
```python
BOT_TOKEN = "*******************************************"
DATABASE_MANAGMENT_SYSTEM = "postgresql"
DATABASE_MANAGMENT_SYSTEM_ASYNC_DRIVER = "asyncpg"
DATABASE_NAME = "standart_library_project_db"
DATABASE_USER = "postgres"
DATABASE_PASSWORD = "postgres"
HOST = "localhost"
PORT = 8000
```
## Базы данных


## Стандартные модели
### Порождающий объект Table который создаёт таблицы в бд при наследовании
```python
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
```
### Базовая абстрактная таблица t_users
```python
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
```
### Базовая абстрактная таблица t_clients
```python
class ClientTableBase(Table):
    __abstract__ = True

    id = Column(BigInteger, primary_key=True, autoincrement=True, index=True)
    i_user_id = Column(BigInteger, index=True)
    dt_dateupd = Column(DateTime, default=datetime.now)
```
### Базовая абстрактная таблица t_bot_messages
```python
class BotTableBase(Table):
    __abstract__ = True

    id = Column(BigInteger, primary_key=True, index=True, default=1)
    s_bot_token = Column(String, unique=True)
    l_admin_ids = Column(postgresql.ARRAY(BigInteger), nullable=True, default=[])
    i_bug_report_chat = Column(BigInteger, nullable=True)
    bool_sending_active = Column(Boolean)
```
### Базовая абстрактная таблица t_bot_messages
```python
class BotMessageTableBase(Table):
    __abstract__ = True

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    i_order_number = Column(SmallInteger)
    s_name = Column(String)
    s_value = Column(String)
    s_description = Column(String)
```

### Регистрация моделей в проекте, используя стандартные модели и Table

```python
# Project models.py
from sqlalchemy import Column, BigInteger, DateTime
from standart_library.model_bases import UserTableBase, ClientTableBase, BotTableBase, Table
from standart_library.model_registry import models_registrator


@models_registrator.register
class UserTable(UserTableBase):
    # Полная копия UserTableBase
    __tablename__ = "t_users"
    

@models_registrator.register
class ClientTable(ClientTableBase):
    # Расширение базовой таблицы
    __tablename__ = "t_clients"

    s_phone_number = Column(String)
    s_name = Column(String)


@models_registrator.register
class BotTable(BotTableBase):
    # Полная копия BotTableBase
    __tablename__ = "t_bots"


@models_registrator.register
class ClientTable(Table):
    # Регистрация собственной таблицы t_clients без наследования базовых полей
    __tablename__ = "t_clients"

    id = Column(BigInteger, autoincrement=True, primary_key=True)
    i_user_id = Column(BigInteger)
    s_name = Column(String)


@models_registrator.register
class PaymentTable(Table):
    # Создание собственной таблицы с нуля
    __tablename__ = "t_payments"

    id = Column(BigInteger, autoincrement=True, primary_key=True)
    i_user_id = Column(BigInteger)
    dt_dateupd = Column(DateTime)
```

### Исключение TableNotRegistredError
```bash
TableNotRegistredError: Модель '{name}' не зарегестрирована! Используйте @models_registrator.register
```
Возникает если в процессе работы фреймворка запрашивается таблица, например `t_users` но она не была зарегестрирована

Решение: использовать @models_registrator.register как в примере выше, перед этим создав модель с соответсвующим `__tablename__`

## Объект ConvertedModelData
Принимает в себя объект от `await sqlalchemy.ext.asyncio.AsyncSession.scalar` и создает полную копию объекта без привязки к БД и позволяет использовать данные из БД после закрытия сессии или уничтожении движка

```python
from sqlalchemy.ext.asyncio import AsyncSession

from standart_library.models import ConvertedModelData
from models import ClientTable

# Пример использования с единичным scalar
async def get_client(v_in_i_user_id: int, v_in_session: AsyncSession):
    try:
        stmt = select(ClientTable)
        result = await v_in_session.scalar(stmt)
        if result is None:
            return ConvertedModelData(scalar_result=None, i_user_id=v_in_i_user_id)
        return ConvertedModelData(result) 
    except Exception as exc:
        # Использование встроенного логера рассматривается ниже
        await write_log_error(exc, {log_i_user_id: v_in_i_user_id})
        return ConvertedModelData(scalar_result=None, i_user_id=v_in_i_user_id)

# Пример использования с множественным scalars
async def get_referals(v_in_i_sponsor_id: int, v_in_session: AsyncSession):
    try:
        stmt = select(ReferalTable).where(ReferalTable.i_sponsor_id == v_in_i_sponsor_id)
        result = await v_in_session.scalars(stmt)
        if result is None:
            return []
        return [ConvertedModelData(referal) for referal in result]
    except Exception as exc:
        # Использование встроенного логера рассматривается ниже
        await write_log_error(exc, {log_i_user_id: v_in_i_sponsor_id})
        return []
```

## Исполнение SQL скрипта 
```python
# Project main.py
import asyncio
import logging

from admin import init_project_path
from handlers import rt
from models import *
from standart_library import setup_base_project_settings, start_project
from standart_library.configure import execute_sql_from_file


async def start():
    init_project_path()
    await setup_base_project_settings(
        v_in_l_admin_ids=[6611891635],
        v_in_i_bug_report_chat = -4216719767,
        v_in_logging_level = logging.INFO,
        v_in_bool_send_report_to_bug_report_chat = True
    )
    # Исполнение SQL скрипта перед началом полинга
    await execute_sql_from_file("base.sql")

    await start_project(True, rt, unknown_message_rt) # Перечень всех Router используемых в проекте)


if __name__ == "__main__":
    asyncio.run(start())
```

### Пример SQL скрипта
```SQL
DELETE FROM t_bot_settings;
--END
INSERT INTO t_bot_settings(l_admin_ids, i_bug_report_chat) VALUES
('{111111111111,2222222222222,3333333333333}'::bigint[], -4216719767); 
--END
```
Обязательно использование `--END` как разделителя операций

## Логирование в проекте
По умолчанию в фреймворке используется заранее созданная таблица `t_logs` и функции `write_log_info` `write_log_error`

### Логирование информации на уровне INFO
```python
async def write_log_info(v_in_msg: str="", v_in_dict_log_data: dict={}):
    """
    :param v_in_msg: str # Первичное сообщение лога
    :param v_in_dict_log_data: dict # Дополнительная информация, например сведения о пользователе 
    Вся передаваемая информация должна быть JSON Сериализуемой
    """
```
#### Вариант 1 - Полная запись
```python
from standart_library.custom_logger import write_log_info


await write_log_info(
    "Начат цикл по отправке вопросов!",
    {
        "i_user_id": message.from_user.id, 
        "user": {
            "id": message.from_user.id,
            "s_firstname": message.from_user.first_name,
            "s_lastname": message.from_user.last_name,
            "s_username": message.from_user.username
        } 
    }
)
```
#### Вариант 2 - Сокращенная запись. Эквивалентна по содержимому Варианту 1
```python
from standart_library.custom_logger import write_log_info, log_i_user_id, user, standart_user_arguments


await write_log_info("Начат цикл по отправке вопросов!", {log_i_user_id: message.from_user.id, user: standart_user_arguments(message)})
```

### Логирование ошибок на уровне ERROR

```python
async def write_log_error(v_in_error: Exception | str, v_in_dict_log_data: dict={}, v_in_bool_send_bug_report=project_settings.SEND_REPORT):
    """
    :param v_in_error: str | Exception # Первичное сообщение лога или объект Exception
    :param v_in_dict_log_data: dict # Дополнительная информация, например сведения о пользователе 
    :param bool_send_bug_report
    Вся передаваемая информация должна быть JSON Сериализуемой
    """
```

#### Вариант 1 - текстовое сообщение ошибки

```python
from aiogram.types import Message, CallbackQuery

from standart_library import bot
from standart_library.custom_logger import write_log_error


async def send_notification(v_in_source: Message | CallbackQuery, v_in_s_msg: str):
    try:
        await bot.send_message(v_in_source.from_user.id, v_in_msg)
    except:
        await write_log_error("Не удалось отправить сообщение!", {log_i_user_id: message.from_user.id, user: standart_user_arguments(v_in_source), "msg": v_in_s_msg})
```

#### Вариант 2 - использование объекта Exception

```python
from aiogram.types import Message, CallbackQuery

from standart_library import bot
from standart_library.custom_logger import write_log_error


async def send_notification(v_in_source: Message | CallbackQuery, v_in_s_msg: str):
    try:
        await bot.send_message(v_in_source.from_user.id, v_in_msg)
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: message.from_user.id, user: standart_user_arguments(v_in_source), "msg": v_in_s_msg})
```

## Использование объекта bot
По умолчанию при старте проекта в фреймворке создается объект CustomBot который является наследником от aiogram.bot но имеет ряд отличий
```python
import aiogram


class CustomBot(aiogram.Bot):
    settings: BotTable
    info: aiogram.types.User
```

### Отправка медиа
`CustomBot` имеет модифицированные методы отправки медиа: `send_photo`, `send_video`, `send_document`. При указании неверного chat_id или media_id они не вызовут исключения и ими можно пользоваться без дополнительного `try` `except` 

Тоже самое касается метода `edit_message_text` и `edit_reply_markup`

#### Обычный aiogram.Bot:
```python
from aiogram import Bot
from loguru import logger

from keyboards import get_profile_keyboard

bot = Bot("BOT_TOKEN")

async def start(v_in_i_user_id: int, v_in_s_photo_id: str):
    msg = await bot.send_message(v_in_i_user_id, "Привет")
    try: # Пример отправки фото
        await bot.send_photo(v_in_i_user_id, v_in_s_photo)
    except Exception as exc:
        logger.error(f"Не удалось отправить фото: {exc}")

    try: # Пример изменения текста сообщения
        await bot.edit_message_text(chat_id=v_in_i_user_id, message_id=msg.message_id, text="Новый текст")
    except Exception as exc:
        logger.error(f"Не удалось поменять текст {exc}")

    try: # Пример изменения клавиатуры
        await bot.edit_reply_markup(chat_id=v_in_i_user_id, message_id=msg.message_id, reply_markup=get_profile_keyboard())
    except Exception as exc:
        logger.error(f"Не удалось поменять текст {exc}")
```

#### CustomBot:
```python
from standart_library import bot
from keyboards import get_profile_keyboard


async def start(v_in_i_user_id: int, v_in_s_photo_id: str):
    msg = await bot.send_message(v_in_i_user_id, "Посмотри на фото:")
    await bot.send_photo(v_in_i_user_id, v_in_s_photo)
    await bot.edit_message_text(chat_id=v_in_i_user_id, text="Ну как тебе?", message_id=msg.message_id)
    await bot.edit_reply_markup(chat_id=v_in_i_user_id, message_id=msg.message_id, reply_markup=get_profile_keyboard())
```

### Удаление предыдущих сообщений
#### Обычный aiogram.Bot:
```python
from aiogram import Bot
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage import MemoryStorage
from aiogram.filters import CommandStart
from loguru import logger

from states import RegistrationState


bot = Bot("BOT_TOKEN")
dispatcher = Dispatcher(storage=MemoryStorage())

@dispatcher.message(CommandStart())
async def start(message: Message, state: FSMContext):
    msg1 = await bot.send_message(v_in_i_user_id, "Привет это пример!") 
    msg2 = await bot.send_message(v_in_i_user_id, "Я хочу показать что я умею")
    msg3 = await bot.send_message(v_in_i_user_id, "Напиши своё имя!")
    await state.set_state(RegistrationState.name)
    await state.update_data(input_name_msg_id=msg3.message_id)


@dispatcher.message(RegistrationState.name)
async def handle_user_input_name(message: Message, state: FSMContext)
    input_name_msg_id = await state.get_value("input_name_msg_id")
    try:
        await bot.delete_message(message.from_user.id, message.message_id)
        await bot.delete_message(message.from_user.id, input_name_msg_id)
    except Exception as exc:
        logger.error(exc)
```

#### CustomBot
```python
from aiogram.types import Message
from aiogram.filters import CommandStart
from standart_library import bot, dispatcher


@dispatcher.message(CommandStart())
async def start(message: Message):
    await bot.send_message(v_in_i_user_id, "Привет это пример!", save_message=False) # Принудительно не сохраняет сообщение в redis
    await bot.send_message(v_in_i_user_id, "Я хочу показать что я умею", save_message=False) # Принудительно не сохраняет сообщение в redis
    await bot.send_message(v_in_i_user_id, "Напиши своё имя!") # save_message=True по умолчанию. Сохраняет сообщение в redis 
    await state.set_state(RegistrationState.name)


@dispatcher.message(RegistrationState.name)
async def handle_user_input_name(message: Message)
    # Добавляем ввод пользователя к сообщениям, которые необходимо удалить
    await bot.append_message_to_delete_list(message.from_user.id, message.message_id) 
    # автоматически удалит сообщение с запросом имени от бота и сообщение от пользователя
    await bot.delete_previous_messages(v_in_i_user_id)
```

### Рассылка нескольким пользователям
```python
from standart_library import bot


async def start(v_in_i_user_id: int):
    # Отправит сообщение каждому админу из списка и запишет все user_id&message_id в redis
    await bot.send_messages_to_different_users(bot.settings.l_admin_ids, "Рассылка админам", f"{bot.info.id}:{v_in_i_user_id}_admins", reply_markup=None)

    # Удалит отправленное сообщение у всех админов
    await bot.delete_messages_from_different_users(f"{bot.info.id}:{v_in_i_user_id}_admins")
```

## Использование шаблонов:

### GPT_bot
```python
# admin.py
import sys
from pathlib import Path


def init_project_path():
    root = Path(__file__).resolve().parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
```

```python
# main.py
import asyncio
import logging

from admin import init_project_path
from handlers import rt
from models import *
from standart_library import setup_base_project_settings, start_project


async def start():
    init_project_path()
    await setup_base_project_settings(
        v_in_l_admin_ids=[11111],
        v_in_logging_level=logging.INFO
    )
    await start_project(True, rt)


if __name__ == "__main__":
    asyncio.run(start())
```

```python
# handlers.py
from aiogram import Router
from aiogram.types import Message
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from standart_library import bot
from standart_library.database_utils import save_to_t_users
from standart_library.message_utils import send_message_to_admin
from standart_library.templates.gpt_bot import gpt_bot_handle_user_message
from standart_library.custom_logger import write_log_info, log_i_user_id, standart_user_arguments, user

rt = Router()


@rt.message(CommandStart())
async def command_start_message_handler(message: Message, state: FSMContext, session: AsyncSession):
    await save_to_t_users(message, session) 
    await bot.send_message(message.from_user.id, "Привет, ты можешь задать мне любой вопрос")
    await send_message_to_admin("Нажал /start", message)
    await write_log_info("Нажал /start", {log_i_user_id: message.from_user.id, user: standart_user_arguments(message)})
    
# Регистрация обработчика запроса gpt на все сообщения
rt.message.register(gpt_bot_handle_user_message)
```

### question_bot
```sql
-- questions.sql
DELETE FROM t_questions;
--END
INSERT INTO t_questions(i_order_number, s_text) VALUES
(1, 'Какой у вас доход'),
(2, 'Напишите номер телефона');
```

```python
# Project models.py
from standart_library.templates.question_bot.model_bases import QuestionsTableBase, AnswersTableBase
from standart_library.model_bases import BotTableBase
from standart_library.model_registry import models_registrator


@models_registrator.register
class BotTable(BotTableBase):
    __tablename__ = "t_bots"
    

@models_registrator.register
class QuestionTable(QuestionsTableBase):
    __tablename__ = "t_questions"


@models_registrator.register
class AnswerTable(AnswersTableBase):
    __tablename__ = "t_answers"
```

```python
# Project admin.py
import sys
from pathlib import Path


def init_project_path():
    root = Path(__file__).resolve().parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
```

```python
# Project main.py
import asyncio
import logging

from admin import init_project_path
from handlers import rt
from models import *
from standart_library import setup_base_project_settings, start_project
from standart_library.configure import execute_sql_from_file

async def start():
    init_project_path()
    await setup_base_project_settings(
        v_in_l_admin_ids=[6611891635],
        v_in_logging_level=logging.DEBUG
    )
    await execute_sql_from_file("questions.sql")
    await start_project(True, rt)


if __name__ == "__main__":
    asyncio.run(start())
```

```python
# handlers.py

from aiogram import Router
from aiogram.types import Message
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from standart_library import bot
from standart_library.database_utils import save_to_t_users
from standart_library.message_utils import send_message_to_admin
from standart_library.templates.question_bot import start_asking_questions, question_rt
from standart_library.custom_logger import write_log_info, log_i_user_id, standart_user_arguments, user

rt = Router()
rt.include_router(question_rt)

@rt.message(CommandStart())
async def command_start_message_handler(message: Message, state: FSMContext, session: AsyncSession):
    await save_to_t_users(message, session) 
    await start_asking_questions(message, state, session)
    await send_message_to_admin("Нажал /start", message)
    await write_log_info("Нажал /start", {log_i_user_id: message.from_user.id, user: standart_user_arguments(message)})
    

async def finalize_asking(message: Message, state: FSMContext, *args, **kwargs):
    await bot.send_message(message.from_user.id, "Спасибо за ваши ответы")
    await state.set_state(None)
    await send_message_to_admin("Закончил отвечать на вопросы", message)
    await write_log_info("Закончил отвечать на вопросы", {log_i_user_id: message.from_user.id, user: standart_user_arguments(message)})


# Регистрируем обработчик который сработает когда вопросы кончатся
question_rt.register_finish_question_handler(finalize_asking)
```

### referal_bot
```python
# Project admin.py
import sys
from pathlib import Path


def init_project_path():
    root = Path(__file__).resolve().parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
```

```python
# Project main.py
import asyncio
import logging

from admin import init_project_path
from handlers import rt
from models import *
from standart_library import setup_base_project_settings, start_project
from standart_library.configure import execute_sql_from_file

async def start():
    init_project_path()
    await setup_base_project_settings(
        v_in_l_admin_ids=[6611891635],
        v_in_logging_level=logging.DEBUG
    )
    await execute_sql_from_file("questions.sql")
    await start_project(True, rt)


if __name__ == "__main__":
    asyncio.run(start())
```

```python
# Project models.py
from sqlalchemy import Column, BigInteger, DateTime
from standart_library.model_bases import UserTableBase, ClientTableBase, BotTableBase, Table
from standart_library.model_registry import models_registrator
from standart_library.templates.referal_bot import ReferalTableBase


@models_registrator.register
class UserTable(UserTableBase):
    # Полная копия UserTableBase
    __tablename__ = "t_users"
    

@models_registrator.register
class ClientTable(ClientTableBase):
    # Расширение базовой таблицы
    __tablename__ = "t_clients"

    s_phone_number = Column(String)
    s_name = Column(String)


class ReferalTable(ReferalTableBase):
    # Полная копия ReferalTableBase
    __tablename__ = "t_referals"

```

