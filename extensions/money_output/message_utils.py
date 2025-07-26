from aiogram.types import Message

from standart_library.init_settings import bot
from .keyboards import get_money_output_admin_approve_keyboard
from .source import *


async def send_money_output_request_to_admin(v_in_message: Message, v_in_s_output_type:str, v_in_i_message_id: int):
    txt = f"id:<code>{v_in_message.from_user.id}</code>\n" + \
          f"Логин: <code>@{v_in_message.from_user.username}</code>\n" + \
          f"Имя:<code>{v_in_message.from_user.first_name}</code>\n" + \
          f"Желает списать: <code>{v_in_message.text} ({v_in_s_output_type})</code>"
    await bot.send_messages_to_different_users(bot.settings.l_money_admin_ids, txt, approve_money_output_key(v_in_message.from_user.id), v_in_reply_markup=get_money_output_admin_approve_keyboard(v_in_message.text, v_in_message.from_user.id, v_in_i_message_id))
