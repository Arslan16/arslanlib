from datetime import datetime, timedelta
from typing import Any
from collections.abc import Callable, Awaitable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery, Update

from .database_utils import is_disallowed_user_exists
from .init_settings import ProjectSettings
from .custom_logger import debug_update


class UserInBlackListError(Exception):
    pass


class DbSessionMiddleware(BaseMiddleware):
    def __init__(self, v_in_asyncsession_maker, redis):
        super().__init__()
        self.asyncsession_maker = v_in_asyncsession_maker
        self.redis = redis

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        async with self.asyncsession_maker() as session:
            data["session"] = session
            data["redis"] = self.redis
            return await handler(event, data)


antispam_database = {}

class AntispamMiddleware(BaseMiddleware):
    def __init__(self, v_in_cooldown: int):
        self.cooldown = timedelta(seconds=v_in_cooldown)

    async def __call__(self, handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
                             event: Message | CallbackQuery, data: dict[str, Any]) -> Any:
        user_id = event.from_user.id
        if user_id in ProjectSettings.bot.settings.l_admin_ids or (hasattr(event, "chat") and event.chat.type != "private"):
            return await handler(event, data)
        else:
            current_time = datetime.now()
            if not (user := antispam_database.get(user_id)):
                antispam_database[user_id] = {'last_message_time': current_time, 'counter': 0, 'in_black_list': 0}
                return await handler(event, data)

            delta = current_time - user.get('last_message_time')
            if user.get('in_black_list') != 0:
                if delta < timedelta(hours=23, minutes=59, seconds=59):
                    return
                else:
                    user['in_black_list'] = 0

            user['counter'] += 1
            i_first_warning_counter: int = 3
            i_last_warning_counter: int = 7
            if delta < self.cooldown and user.get("counter", 0) > i_first_warning_counter:
                user['last_message_time'] = current_time
                if user.get('counter', 0) == i_first_warning_counter:
                    await ProjectSettings.bot.send_message(chat_id=event.from_user.id,
                        text=f'Отправляйте сообщения не чаще чем раз в {self.cooldown} секунд/у')
                if user.get('counter', 0) == i_last_warning_counter:
                    user['in_black_list'] = 1
                    await ProjectSettings.bot.send_message(chat_id=event.from_user.id,
                        text='Вы добавлены в черный список, бот будет доступен через сутки')
                else:
                    # Новое уведомление о слишком быстром нажатии на кнопки
                    # Уведомление добавлено для информирования пользователя о нарушении антиспам-ограничения
                    await ProjectSettings.bot.send_message(chat_id=event.from_user.id,
                        text=f'Вы слишком быстро нажимаете на кнопки, подождите {self.cooldown - delta} секунд')
                print("middlewares.py:104 IgnoreUpdate()")
                return

            user['counter'], user['last_message_time'] = 0, current_time
            return await handler(event, data)


class CheckAllowedUserMiddleware(BaseMiddleware):
    async def __call__(self, handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
                             event: Message | CallbackQuery, data: dict[str, Any]):
        session = data["session"]
        if await is_disallowed_user_exists(event.from_user.id, event.from_user.username, session):
            return
            #await bot.send_message(
            # event.from_user.id,
            # "Вы заблокированны, обратитесь в техническую поддержку\n@superradik_pro")
        else:
            return await handler(event, data)


class DebugUpdateMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: Update, data: dict):
        await debug_update(event)
        return await handler(event, data)


__all__: list[str] = [
    "AntispamMiddleware",
    "DbSessionMiddleware",
    "UserInBlackListError",
    "CheckAllowedUserMiddleware",
    "DebugUpdateMiddleware"
]
