from aiogram import Router, F
from aiogram.types import ContentType, CallbackQuery, Message
from aiogram.filters.command import Command
from sqlalchemy import distinct, select
from datetime import datetime
from aiogram.fsm.context import FSMContext
from sqlalchemy import text as sqltext
from sqlalchemy.ext.asyncio import AsyncSession

from .utils import *
from .states import *
from .keyboards import *
from .custom_logger import *
from .model_registry import models_registrator


admin_rt = Router()
unknown_message_rt = Router()


@admin_rt.callback_query(lambda c: c.data.startswith("change_month_"))
async def change_month_handler(callback: CallbackQuery):
    try:
        data = callback.data.split("_")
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
            chat_id=callback.from_user.id,
            message_id=callback.message.message_id,
            reply_markup=generate_calendar_markup(year, month)
        )
    except Exception as exc:
        await write_log_error(exc, {log_i_user_id: callback.from_user.id, "user": standart_user_arguments(callback)})


@admin_rt.callback_query(DateSelection.start_date)
async def f_start_date(callback: CallbackQuery, state: FSMContext):
    data = callback.data.split("_")
    date_obj = datetime.now()
    cur_year = int(date_obj.strftime('%#Y'))
    cur_month = int(date_obj.strftime('%#m'))
    if data[0] == "day":
        await bot.delete_message(callback.from_user.id, callback.message.message_id)
        day, month, year = data[1], data[2], data[3]
        start_date = f"{day}.{month}.{year}"
        logger.debug(f"admin_commands.py f_start_date Выбрана дата начала: {start_date}")
        await state.update_data(start_date=start_date)
        await bot.send_message(callback.from_user.id, "Выберите дату окончания:", reply_markup=generate_calendar_markup(cur_year, cur_month))
        await state.set_state(DateSelection.end_date)


@admin_rt.callback_query(DateSelection.end_date)
async def f_end_date(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    data = callback.data.split("_")
    dict_data = await state.get_data()
    if data[0] == "day":
        await bot.delete_message(callback.from_user.id, callback.message.message_id)
        day, month, year = data[1], data[2], data[3]
        end_date = datetime.strptime(f"{day}.{month}.{year} 23:59:59", '%d.%m.%Y %H:%M:%S')
        logger.debug(f"admin_commands.py f_end_date Выбрана дата конца: {end_date}")
        user_data = await state.get_data()
        start_date =  datetime.strptime(user_data.get("start_date"), "%d.%m.%Y")
        if dict_data["type_operation"] == "usr":
            await export_from_table_and_send(callback.from_user.id, start_date, end_date, models_registrator.t_users, session)
        if dict_data["type_operation"] == "clients":
            await export_from_table_and_send(callback.from_user.id, start_date, end_date, models_registrator.t_clients, session)
        if dict_data["type_operation"] == "send_all":
            await state.set_state(AdminState.newsletter)
            msg = await bot.send_message(callback.from_user.id, "Введите текст рассылки", reply_markup=get_cancel_newsletter())
            await state.update_data(start_date=start_date.strftime('%d.%m.%Y'), end_date=end_date.strftime('%Y-%m-%d %H:%M:%S'), i_msg_id=msg.message_id)
            return
        await state.clear()


@admin_rt.message(AdminState.newsletter, F.text)
async def input_text_to_newsletter(message: Message, state: FSMContext, session: AsyncSession):
    await state.set_state(None)
    dict_data = await state.get_data()
    await bot.delete_message(message.from_user.id, dict_data["i_msg_id"])
    if len(message.text) > 0:
        start_date =  datetime.strptime(dict_data.get("start_date"), "%d.%m.%Y")
        end_date = datetime.strptime(dict_data["end_date"], '%Y-%m-%d %H:%M:%S')
        l_users = await get_users_by_date_range_for_newsletter(start_date, end_date, session)
        await send_newsletter(message.from_user.id, message.text, l_users, session)
    else:
        await bot.send_message(message.from_user.id, "Длина сообщений должна быть больше 0")


@admin_rt.callback_query(AdminState.newsletter)
async def cancel_newsletter_btn_handler(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await bot.delete_message(callback.from_user.id, callback.message.message_id)


@admin_rt.message(Command("usr"), private_chat)
async def usr_command_handler(message: Message, state: FSMContext):
    if message.from_user.id in bot.settings.l_admin_ids:
        date_obj = datetime.now()
        msg = await bot.send_message(message.from_user.id,"Выберите дату начала:", reply_markup=generate_calendar_markup(date_obj.year, date_obj.month))
        await state.update_data(msg_id=msg.message_id, type_operation="usr")
        await state.set_state(DateSelection.start_date)


@admin_rt.message(Command("clients"), private_chat)
async def drop_to_excel(message: Message, state: FSMContext):
    if message.from_user.id in bot.settings.l_admin_ids:
        date_obj = datetime.now()
        msg = await bot.send_message(message.from_user.id,"Выберите дату начала:", reply_markup=generate_calendar_markup(date_obj.year, date_obj.month))
        await state.update_data(msg_id=msg.message_id, type_operation="clients")
        await state.set_state(DateSelection.start_date)


@admin_rt.message(Command("dt_send_all"), private_chat)
async def drop_to_excel(message: Message, state: FSMContext):
    if message.from_user.id in bot.settings.l_admin_ids:
        if bot.settings.bool_sending_active is False:
            date_obj = datetime.now()
            msg = await bot.send_message(message.from_user.id,"Выберите дату начала:", reply_markup=generate_calendar_markup(date_obj.year, date_obj.month))
            await state.update_data(msg_id=msg.message_id, type_operation="send_all")
            await state.set_state(DateSelection.start_date)
        else:
            await bot.send_message(message.from_user.id, "Другая рассылка уже активна!")


@admin_rt.message(Command("send_all"), private_chat)
async def send_message_all(message: Message, session: AsyncSession):
    """Формат: /send_all start_id end_id *Текст. Отправляет текст пользователям начиная с пользователя start_id
     и заканчивая пользователем (end_id минус start_id)"""
    logger.info(f"Функция send_message_all Активирована!")
    if message.from_user.id in bot.settings.l_admin_ids:
        logger.info(f"if message.from_user.id in bot.settings.l_admin_ids: {message.from_user.id in bot.settings.l_admin_ids}") 
        logger.info(f"{bot.settings.bool_sending_active=}")
        if bot.settings.bool_sending_active is False:
            logger.info(f"if bot.settings.bool_sending_active is False {bot.settings.bool_sending_active=}")
            txt = message.text.replace('/send_all ', '')
            msg = txt.split(" ", maxsplit=2)
            start_id, end_id, msg = int(msg[0]), int(msg[1]), msg[2]
            limit = end_id - start_id + 1
            if len(msg) > 0:
                logger.info("admin_commands.py:108 send_message_all Рассылка активирована!")
                result = await session.execute(select(distinct(models_registrator.t_users.i_user_id).label("i_user_id"), models_registrator.t_users.id).order_by(models_registrator.t_users.id).offset(start_id-1).limit(limit))
                await send_newsletter(message.from_user.id, msg, result.all(), session)
            else: 
                await bot.send_message(chat_id=message.from_user.id, 
                    text='Не правильный формат команды! Формат:\n/send_all start_id end_id *Текст сообщения ')
        else:
            logger.info("admin_commands.py:168 send_message_all Другая рассылка уже активирована!")
            # await bot.send_message(message.from_user.id, "Другая рассылка уже активна, подождите!")
    else:
        logger.info(f"У пользователя не достаточно прав!") 
        await bot.send_message(chat_id=message.from_user.id, text="Не достаточно прав!")


@admin_rt.message(Command("get_chat"))
async def get_chat_handler(message: Message):
    logger.info(f"get_chat_handler {message.chat.id=}")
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
        await state.update_data(is_in_admin_mode=True)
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
async def unknown_private_message_handler(message: Message, state: FSMContext):
    if message.reply_to_message and message.from_user.id in bot.settings.l_admin_ids:
        end_id = message.reply_to_message.text.find('\n')
        user_id = message.reply_to_message.text[3:end_id]
        txt_to_user = "Сообщение от администратора:\n\n" + message.text
        await bot.send_message(chat_id=user_id, text=txt_to_user)
        await bot.send_message(message.from_user.id, f"Доставлено {user_id}")
    elif message.forward_from_chat:
        logger.info(f"Сообщение переслано от пользователя {message.from_user.id} Чат {message.forward_from_chat.first_name} id={message.forward_from_chat.id}")
        if message.from_user.id in bot.settings.l_admin_ids:
            await bot.send_message(message.from_user.id, f"{message.forward_from_chat.id}")
    else:
        bool_is_admin = await state.get_value("is_in_admin_mode")
        for chat in bot.settings.l_admin_ids: 
            if message.from_user.id == chat and bool_is_admin is True:
                pass
            else:
                try:
                    await bot.send_message(chat_id=chat, 
                            text=f"id:{message.from_user.id}\n@{message.from_user.username}\nСообщение:\n{message.text}")
                except Exception as e:
                    logger.error(e)
