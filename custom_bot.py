import json
import sys

from aiogram import Bot
from aiogram.types import (
    ChatIdUnion,
    InputFileUnion,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    FSInputFile
)
from redis.asyncio.client import Redis
from loguru import logger

from .models import ConvertedModelData
from .model_bases import BotTableBase


class CustomBot(Bot):
    settings: BotTableBase = ConvertedModelData(l_admin_ids=[])

    async def setup_bot_variables(
        self,
        v_in_settings: BotTableBase,
        v_in_redis: Redis
    ):
        if not hasattr(v_in_settings, "l_admin_ids") and not hasattr(v_in_settings, "l_money_admin_ids"):
            logger.error("BotSettings hasn't attributes l_admin_ids and l_money_admin_ids. Abort!")
            sys.exit()
        self.settings = v_in_settings
        self.info = await self.get_me()
        self.redis = v_in_redis
        self.redis_message_key = lambda chat_id: f"bot:{self.info.id}:chat:{chat_id}:messages"

    async def send_message(
        self,
        chat_id: ChatIdUnion,
        text: str,
        *,
        save_message: bool = True,
        reply_markup: InlineKeyboardMarkup | ReplyKeyboardMarkup=None,
        **kwargs
    ):
        sended_message = await super().send_message(
            chat_id=chat_id,
            text=text,
            reply_markup=reply_markup,
            **kwargs
        )
        if sended_message.chat.type == "private" and save_message is True:
            await self.redis.rpush(self.redis_message_key(chat_id), sended_message.message_id)
        return sended_message

    async def send_photo(
        self,
        chat_id: ChatIdUnion,
        photo: InputFileUnion,
        *,
        save_message: bool = True,
        reply_markup: InlineKeyboardMarkup | ReplyKeyboardMarkup=None,
        **kwargs
    ):
        try:
            sended_message = await super().send_photo(
                chat_id=chat_id,
                photo=photo,
                reply_markup=reply_markup,
                **kwargs
            )
            if sended_message.chat.type == "private" and save_message is True:
                await self.redis.rpush(self.redis_message_key(chat_id), sended_message.message_id)
            return sended_message
        except Exception as exc:
            logger.error(f"custom_bot.py:33 send_photo {exc}")

    async def send_video(
        self,
        chat_id: ChatIdUnion,
        video, *,
        save_message: bool = True,
        reply_markup: InlineKeyboardMarkup | ReplyKeyboardMarkup=None,
        **kwargs
    ):
        try:
            sended_message = await super().send_video(
                chat_id=chat_id,
                video=video,
                reply_markup=reply_markup,
                **kwargs
            )
            if sended_message.chat.type == "private" and save_message is True:
                await self.redis.rpush(self.redis_message_key(chat_id), sended_message.message_id)
            return sended_message
        except Exception as exc:
            logger.error(f"custom_bot.py:42 send_video {exc}")

    async def send_document(
        self,
        chat_id: ChatIdUnion,
        document,
        *,
        save_message: bool = True,
        reply_markup: InlineKeyboardMarkup | ReplyKeyboardMarkup=None,
        **kwargs
    ):
        try:
            sended_message = await super().send_document(
                chat_id=chat_id,
                document=document,
                reply_markup=reply_markup,
                **kwargs
            )
            if sended_message.chat.type == "private" and save_message is True:
                await self.redis.rpush(self.redis_message_key(chat_id), sended_message.message_id)
            return sended_message
        except Exception as exc:
            logger.error(f"custom_bot.py:51 send_document {exc}")

    async def delete_previous_messages(
        self,
        v_in_i_chat_id: int
    ):
        try:
            message_ids = await self.redis.lrange(self.redis_message_key(v_in_i_chat_id), 0, -1)
            l_message_ids = list(map(int, message_ids))
            if l_message_ids:
                await self.delete_messages(v_in_i_chat_id, l_message_ids)
        except Exception as exc:
            logger.error(f"custom_bot.py:60 delete_previous_messages {exc}")
        await self.redis.delete(self.redis_message_key(v_in_i_chat_id))

    async def append_message_id_to_delete_list(
        self,
        v_in_i_chat_id: int,
        *msgs: tuple[int]
    ):
        try:
            await self.redis.rpush(self.redis_message_key(v_in_i_chat_id), *msgs)
        except Exception as exc:
            logger.error(f"custom_bot.py:67 append_message_id_to_delete_list {exc}")

    async def delete_message(
        self,
        v_in_i_user_id: int,
        v_in_message_id: int,
        v_in_request_timeout: int | None = None
    ):
        try:
            await super().delete_message(v_in_i_user_id, v_in_message_id, v_in_request_timeout)
        except Exception as exc:
            logger.error(f"custom_bot.py:73 delete_message {exc}")

    async def delete_messages_from_different_users(
        self,
        v_in_s_redis_key: str
    ):
        """Удаляет сообщения из всех чатов в которые были отправлены\n
        Использует для удаления ключ redis под которым должен быть dict {user_id:message_id} """
        raw_dict = await self.redis.get(v_in_s_redis_key)
        logger.debug(f"bot.delete_messages_from_different_users {v_in_s_redis_key=} {raw_dict=}")
        dict_messages = dict(json.loads(raw_dict))
        for i_user_id, i_message_id in dict_messages.items():
            await self.delete_message(i_user_id, i_message_id)

    async def send_messages_to_different_users(
        self,
        v_in_l_i_user_id: list[int | str],
        v_in_s_text: str,
        v_in_s_redis_key: str,
        v_in_reply_markup: InlineKeyboardMarkup = None
    ):
        """Бот отправляет сообщение v_in_s_text и разметкой v_in_reply_markup каждому из v_in_l_i_user_id\n
        Собирает все сообщения в dict i_user_id:i_message_id под ключом v_in_s_redis_key"""
        sended_messages: dict = {}
        for i_user_id in v_in_l_i_user_id:
            try:
                sended_message = await self.send_message(
                    chat_id=i_user_id,
                    text=v_in_s_text,
                    save_message=False,
                    reply_markup=v_in_reply_markup,
                    parse_mode="html"
                )
                sended_messages[i_user_id] = sended_message.message_id
            except Exception as exc:
                logger.error(f"custom_bot.py:93 send_messages_to_different_users {exc}")
        logger.debug(f"bot.send_messages_to_different_users {v_in_s_redis_key=} {sended_messages=}")
        await self.redis.set(v_in_s_redis_key, json.dumps(sended_messages))

    async def edit_message_text(
        self,
        text: str,
        chat_id: int | str,
        message_id: int,
        reply_markup: InlineKeyboardMarkup | None = None,
        **kwargs
    ):
        try:
            return await super().edit_message_text(
                text=text,
                chat_id=chat_id,
                message_id=message_id,
                reply_markup=reply_markup,
                **kwargs
            )
        except Exception as exc:
            logger.error(f"custom_bot.py:93 edit_message_text {exc}")

    async def edit_message_reply_markup(
        self,
        chat_id: int | str,
        message_id: int,
        reply_markup: InlineKeyboardMarkup | None = None,
        **kwargs
    ):
        try:
            return await super().edit_message_reply_markup(
                chat_id=chat_id,
                message_id=message_id,
                reply_markup=reply_markup,
                **kwargs
            )
        except Exception as exc:
            logger.error(f"custom_bot.py:93 edit_message_reply_markup {exc}")


    async def send_local_file(
        self,
        chat_id: ChatIdUnion,
        file_path: str,
        file_name: str | None = None
    ):
        try:
            await self.send_document(
                chat_id=chat_id,
                document=FSInputFile(file_path, file_name)
            )
        except Exception as exc:
            logger.error(exc)


class EmptyBot(CustomBot):
    def __init__(self, *args, **kwargs):
        ...
