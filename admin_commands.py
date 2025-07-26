import asyncio
from aiogram import Router, F
from aiogram.types import ContentType, CallbackQuery, Message, ErrorEvent
from aiogram.exceptions import TelegramRetryAfter
from aiogram.filters.command import Command
from sqlalchemy import distinct, select
from datetime import datetime
from aiogram.fsm.context import FSMContext
from sqlalchemy import func, text as sqltext
from sqlalchemy.ext.asyncio import AsyncSession

from .utils import *
from .states import *
from .keyboards import *
from .custom_logger import *

from models import UserTable, ClientTableBase

admin_rt = Router()
unknown_message_rt = Router()


@admin_rt.error()
async def exception_handler(event: ErrorEvent):
    user_data = None
    i_user_id = None
    if hasattr(event.update, "callback_query") and isinstance(event.update.callback_query, CallbackQuery):
        user_data = standart_user_arguments(event.update.callback_query)
        i_user_id = event.update.callback_query.from_user.id
    if hasattr(event.update, "message") and isinstance(event.update.message, Message):
        user_data = standart_user_arguments(event.update.message)
        i_user_id = event.update.message.from_user.id
    await write_log_error(event.exception, {log_i_user_id: i_user_id, user: user_data})


@admin_rt.callback_query(lambda c: c.data.startswith("change_month_"))
async def change_month_handler(callback_query: CallbackQuery):
    try:
        data = callback_query.data.split("_")
        year = int(data[2])
        month = int(data[3])
        # Проверка границ месяца
        if month < 1:
            month = 12
            year -= 1
        elif month > 12:
            month = 1
            year += 1
        await bot.edit_message_reply_markup(
            chat_id=callback_query.from_user.id,
            message_id=callback_query.message.message_id,
            reply_markup=generate_calendar_markup(year, month)
        )
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: callback_query.from_user.id, "user": standart_user_arguments(callback_query)})


@admin_rt.callback_query(DateSelection.start_date)
async def f_start_date(callback_query: CallbackQuery, state: FSMContext):
    await bot.delete_message(callback_query.from_user.id, callback_query.message.message_id)
    data = callback_query.data.split("_")
    date_obj = datetime.now()
    cur_year = int(date_obj.strftime('%#Y'))
    cur_month = int(date_obj.strftime('%#m'))
    if data[0] == "day":
        day, month, year = data[1], data[2], data[3]
        start_date = f"{day}.{month}.{year}"
        await state.update_data(start_date=start_date)
        await bot.send_message(callback_query.from_user.id, "Выберите дату окончания:", reply_markup=generate_calendar_markup(cur_year, cur_month))
        await state.set_state(DateSelection.end_date)


@admin_rt.callback_query(DateSelection.end_date)
async def f_end_date(callback_query: CallbackQuery, state: FSMContext, session: AsyncSession):
    await bot.delete_message(callback_query.from_user.id, callback_query.message.message_id)
    data = callback_query.data.split("_")
    dict_data = await state.get_data()
    if data[0] == "day":
        day, month, year = data[1], data[2], data[3]
        end_date = f"{day}.{month}.{year}"
        end_date = datetime.strptime(end_date, '%d.%m.%Y')
        user_data = await state.get_data()
        start_date =  datetime.strptime(user_data.get("start_date"), "%d.%m.%Y")
        if dict_data["type_operation"] == "usr":
            await export_from_table_and_send(callback_query.from_user.id, start_date, end_date, UserTable, session)
        if dict_data["type_operation"] == "clients":
            await export_from_table_and_send(callback_query.from_user.id, start_date, end_date, ClientTable, session)
        await state.clear()


@admin_rt.message(Command("usr"))
async def usr_command_handler(message: Message, state: FSMContext):
    if message.from_user.id in bot.settings.l_admin_ids:
        date_obj = datetime.now()
        msg = await bot.send_message(message.from_user.id,"Выберите дату начала:", reply_markup=generate_calendar_markup(date_obj.year, date_obj.month))
        await state.update_data(msg_id=msg.message_id, type_operation="usr")
        await state.set_state(DateSelection.start_date)


@admin_rt.message(Command("clients"))
async def drop_to_excel(message: Message, state: FSMContext):
    if message.from_user.id in bot.settings.l_admin_ids:
        date_obj = datetime.now()
        msg = await bot.send_message(message.from_user.id,"Выберите дату начала:", reply_markup=generate_calendar_markup(date_obj.year, date_obj.month))
        await state.update_data(msg_id=msg.message_id, type_operation="clients")
        await state.set_state(DateSelection.start_date)


@admin_rt.message(Command("send_all"), private_chat)
async def send_message_all(message: Message, session: AsyncSession):
    """Формат: /send_all start_id end_id *Текст. Отправляет текст пользователям начиная с пользователя start_id
     и заканчивая пользователем (end_id минус start_id)"""
    if message.from_user.id in bot.settings.l_admin_ids:
        report = ["Отчет о рассылке\nuser_id user_name status\n\n"]
        txt = message.text.replace('/send_all ', '')
        msg = txt.split(" ", maxsplit=2)
        start_id, end_id, msg = int(msg[0]), int(msg[1]), msg[2]
        limit = end_id - start_id
        if len(msg) > 0:
            for chat in bot.settings.l_admin_ids:
                try:
                    if chat != message.from_user.id: await bot.send_message(chat, text=f"Рассылка:\n{msg}")
                except Exception as e:
                    logger.error(e)

            result = await session.execute(select(distinct(UserTable.i_user_id).label("i_user_id"), UserTable.s_username).offset(start_id-1).limit(limit))
            
            chats = result.mappings().fetchall()
            counter = 1
            for chat in bot.settings.l_admin_ids: 
                try:
                    await bot.send_message(chat_id=chat, text=f'всего пользователей: {len(chats)}')
                except Exception as e:
                    logger.error(e)
            for chat in chats:
                status = ""
                try:
                    status += f"{counter}. id:{chat['i_user_id']} @{chat['s_username']} "
                    await bot.send_message(chat['i_user_id'], text=msg)
                    status += "ОК\n"
                    report.append(status)
                    counter += 1
                    await asyncio.sleep(2)
                except TelegramRetryAfter as e:
                    logger.error(f"{e} \nрассылка отложена на 5 минут")
                    for chat_id in bot.settings.l_admin_ids: 
                        try:
                            await bot.send_message(chat_id, str(e))
                        except Exception as e:
                            logger.error(f"admin_commands.py Отправка админам {e}")
                    logger.error(e)
                    await asyncio.sleep(300)
                    await bot.send_message(chat['i_user_id'], text=msg)
                    status += "ОК\n"
                    report.append(status)
                    counter += 1
                except Exception as e:
                    logger.error(e)
                    status += f"BAD {e}\n"
                    report.append(status)
                    counter += 1
                    await asyncio.sleep(2)
                    logger.error(f'Ошибка при рассылке сообщения: {e}')

            report = " ".join(report)
            logger.info(report)

            for chat in bot.settings.l_admin_ids:
                try:
                    await bot.send_message(chat_id=chat, text=report)
                except Exception as e:
                    logger.error(f"admin_commands.py send_message_all ERROR {e}")
        else: 
            await bot.send_message(chat_id=message.from_user.id, 
                text='Не правильный формат команды! Формат:\n/send_all start_id end_id *Текст сообщения ')
    else: 
        await bot.send_message(chat_id=message.from_user.id, text="Не достаточно прав!")


@admin_rt.message(Command("get_chat"))
async def get_chat_handler(message: Message):
    print(f"{message.chat.id}")
    await bot.send_message(message.chat.id, text=f"{message.chat.id}")


@admin_rt.message(Command("del_me"), private_chat)
async def del_me_command_handler(message: Message, session: AsyncSession):
    try:
        if message.from_user.id in bot.settings.l_admin_ids:
            if len(user_id := message.text.replace("/del_me", "")) > 0 and user_id.isdigit():
                await session.execute(sqltext(f"CALL rm_from_db({message.from_user.id})"))
                await session.commit()
                await write_log_info(f"Администратор удалил из базы пользователя", {log_i_user_id: message.from_user.id, "admin": standart_user_arguments(message), "user_id_to_delete": int(user_id)})
                await bot.send_message(message.from_user.id, f"Вы удалили из базы пользователя")
            else:
                await session.execute(sqltext(f"CALL rm_from_db({message.from_user.id})"))
                await session.commit()
                await write_log_info(f"Администратор удалил себя из базы", {log_i_user_id: message.from_user.id, "admin": standart_user_arguments(message)})
                await bot.send_message(message.from_user.id, f"Вы удалены из базы")
    except Exception as exc:
        await session.rollback()
        await write_log_error(exc, {log_i_user_id: message.from_user.id, "admin": standart_user_arguments(message)})


@admin_rt.message(Command("admin"))
async def admin_state_activate_message_handler(message: Message, state: FSMContext):
    if message.from_user.id in bot.settings.l_admin_ids:
        await state.set_state(AdminState.admin)
        await bot.send_message(message.from_user.id, "Режим администратора активирован!")


@admin_rt.message(Command("block"), private_chat)
async def block_user_handler(message: Message, session: AsyncSession):
    if message.from_user.id in bot.settings.l_admin_ids:
        s_user_id = message.text.replace("/block ", "")
        if len(s_user_id) > 0 and s_user_id.isdigit():
            await save_to_t_disallowed_users(int(s_user_id), None, session)
            await bot.send_message(message.from_user.id, "Пользователь заблокирован")
        elif len(s_user_id) > 0 and "@" in s_user_id:
            await save_to_t_disallowed_users(None, s_user_id.replace("@", ""), session)
            await bot.send_message(message.from_user.id, "Пользователь заблокирован")
        else:
            await bot.send_message(message.from_user.id, "Формат команды\n\nПо ИД:\n/block 123456\n\nПо юзернейм:\n/block @юзернейм")


@admin_rt.message(Command("unblock"), private_chat)
async def unblock_user_handler(message: Message, session: AsyncSession):
    if message.from_user.id in bot.settings.l_admin_ids:
        s_user_id = message.text.replace("/unblock ", "")
        if len(s_user_id) > 0 and s_user_id.isdigit():
            await remove_user_from_disallowed_user(int(s_user_id), None, session)
            await bot.send_message(message.from_user.id, "Пользователь разблокирован")
        elif len(s_user_id) > 0 and "@" in s_user_id:
            await remove_user_from_disallowed_user(None, s_user_id.replace("@", ""), session)
            await bot.send_message(message.from_user.id, "Пользователь разблокирован")
        else:
            await bot.send_message(message.from_user.id, "Формат команды\n\nПо ИД:\n/unblock 123456\n\nПо юзернейм:\n/block @юзернейм")


@admin_rt.message(F.content_type == ContentType.PHOTO, private_chat)
async def get_photo_file_id(message: Message):
    if message.from_user.id in bot.settings.l_admin_ids:
        await bot.send_message(message.from_user.id, str(message.photo[-1].file_id))


@admin_rt.message(F.content_type == ContentType.VOICE, private_chat)
async def get_voice_file_id(message: Message):
    if message.from_user.id in bot.settings.l_admin_ids:
        await bot.send_message(message.from_user.id, str(message.voice.file_id))


@admin_rt.message(F.content_type == ContentType.VIDEO, private_chat)
async def get_video_file_id(message: Message):
    if message.from_user.id in bot.settings.l_admin_ids:
        await bot.send_message(message.from_user.id, str(message.video.file_id))


@admin_rt.message(F.content_type == ContentType.VIDEO_NOTE, private_chat)
async def get_video_note_file_id(message: Message):
    if message.from_user.id in bot.settings.l_admin_ids:
        await bot.send_message(message.from_user.id, str(message.video_note.file_id))


@admin_rt.message(F.content_type == ContentType.AUDIO, private_chat)
async def get_audio_file_id(message: Message):
    if message.from_user.id in bot.settings.l_admin_ids:
        await bot.send_message(message.from_user.id, str(message.from_user.id,message.audio.file_id))


@admin_rt.message(F.content_type == ContentType.DOCUMENT, private_chat)
async def get_document_file_id(message: Message):
    if message.from_user.id in bot.settings.l_admin_ids:
        await bot.send_message(message.from_user.id, str(message.document.file_id))


@admin_rt.message(F.new_chat_members)
async def delete_group_message_new_chat_memebers(message: Message):
    await bot.delete_message(message.chat.id, message.message_id)
    await write_log_info("Удалено сообщение о вступлении | уходе из группы")


@admin_rt.message(F.left_chat_member)
async def delete_group_message_left_chat_members(message: Message):
    await bot.delete_message(message.chat.id, message.message_id)
    await write_log_info("Удалено сообщение об уходе из группы")


@unknown_message_rt.message(F.text, private_chat)
async def unknown_private_message_handler(message: Message):
    if message.reply_to_message and message.from_user.id in bot.settings.l_admin_ids:
        end_id = message.reply_to_message.text.find('\n')
        user_id = message.reply_to_message.text[3:end_id]
        txt_to_user = "Сообщение от администратора:\n\n" + message.text
        await bot.send_message(chat_id=user_id, text=txt_to_user)
        await bot.send_message(message.from_user.id, f"Доставлено {user_id}")
        if message.from_user.id != RADIK_ID: await bot.send_message(RADIK_ID, f"id:{message.from_user.id}\n@{message.from_user.username}\n\nОтветил пользователю\nid:{user_id}\n\n{message.text}")
    elif message.forward_from_chat:
        logger.info(f"Сообщение переслано от пользователя {message.from_user.id} Чат {message.forward_from_chat.first_name} id={message.forward_from_chat.id}")
        if message.from_user.id in bot.settings.l_admin_ids:
            await bot.send_message(message.from_user.id, f"{message.forward_from_chat.id}")
    else:
        for chat in bot.settings.l_admin_ids: 
            try:
                await bot.send_message(chat_id=chat, 
                    text=f"id:{message.from_user.id}\n@{message.from_user.username}\nСообщение:\n{message.text}")
            except Exception as e:
                logger.error(e)
