import asyncio

from datetime import datetime

from aiogram import Router, F
from aiogram.types import ContentType, CallbackQuery, Message, ErrorEvent
from aiogram.filters.command import Command
from aiogram.fsm.context import FSMContext

from sqlalchemy import select
from sqlalchemy import text as sqltext, func
from sqlalchemy.ext.asyncio import AsyncSession

from .init_settings import ProjectSettings
from .custom_logger import (
    write_log_error,
    write_log_info,
    standart_user_arguments,
    log_i_user_id,
    user,
    logger
)
from .states import AdminState, DateSelection
from .keyboards import (
    generate_calendar_markup,
    get_cancel_newsletter,
    get_choose_media_type_keyboard,
    get_pass_newsletter_links_input_keyboard
)
from .utils import (
    private_chat,
    export_from_table_and_send,
    is_url_correct
)
from .database_utils import (
    get_users_by_date_range_for_newsletter,
    save_to_t_disallowed_users,
    remove_user_from_disallowed_user
)
from .message_utils import send_newsletter, send_plain_text_to_admin
from .model_registry import models_registrator
from .source import dict_russian_content_types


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
        await ProjectSettings.bot.edit_message_reply_markup(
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
        await ProjectSettings.bot.delete_message(callback.from_user.id, callback.message.message_id)
        day, month, year = data[1], data[2], data[3]
        start_date = f"{day}.{month}.{year}"
        logger.debug(f"admin_commands.py f_start_date Выбрана дата начала: {start_date}")
        await state.update_data(start_date=start_date)
        await ProjectSettings.bot.send_message(
            chat_id=callback.from_user.id,
            text="Выберите дату окончания:",
            reply_markup=generate_calendar_markup(cur_year, cur_month)
        )
        await state.set_state(DateSelection.end_date)


@admin_rt.callback_query(DateSelection.end_date)
async def f_end_date(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    data = callback.data.split("_")
    dict_data = await state.get_data()
    if data[0] == "day":
        await ProjectSettings.bot.delete_message(callback.from_user.id, callback.message.message_id)
        day, month, year = data[1], data[2], data[3]
        end_date = datetime.strptime(f"{day}.{month}.{year} 23:59:59", '%d.%m.%Y %H:%M:%S')
        logger.debug(f"admin_commands.py f_end_date Выбрана дата конца: {end_date}")
        user_data = await state.get_data()
        start_date =  datetime.strptime(user_data.get("start_date"), "%d.%m.%Y")
        if dict_data["type_operation"] == "usr":
            await export_from_table_and_send(
                v_in_i_user_id=callback.from_user.id,
                v_in_dt_start_date=start_date,
                v_in_dt_end_date=end_date,
                v_in_table=models_registrator.t_users,
                v_in_session=session
            )
        if dict_data["type_operation"] == "clients":
            await export_from_table_and_send(
                v_in_i_user_id=callback.from_user.id,
                v_in_dt_start_date=start_date,
                v_in_dt_end_date=end_date,
                v_in_table=models_registrator.t_clients,
                v_in_session=session
            )
        if dict_data["type_operation"] == "dt_send_all":
            await state.set_state(AdminState.choose_newsletter_type)
            msg = await ProjectSettings.bot.send_message(
                chat_id=callback.from_user.id,
                text="Введите тип рассылки",
                reply_markup=get_choose_media_type_keyboard()
            )
            await state.update_data(
                start_date=start_date.strftime('%d.%m.%Y'),
                end_date=end_date.strftime('%Y-%m-%d %H:%M:%S'),
                i_msg_id=msg.message_id
            )
            return
        await state.clear()


@admin_rt.message(Command("usr"), private_chat)
async def usr_command_handler(message: Message, state: FSMContext):
    if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
        date_obj = datetime.now()
        msg = await ProjectSettings.bot.send_message(
            chat_id=message.from_user.id,
            text="Выберите дату начала:",
            reply_markup=generate_calendar_markup(date_obj.year, date_obj.month)
        )
        await state.update_data(msg_id=msg.message_id, type_operation="usr")
        await state.set_state(DateSelection.start_date)


@admin_rt.message(Command("clients"), private_chat)
async def drop_to_excel(message: Message, state: FSMContext):
    if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
        date_obj = datetime.now()
        msg = await ProjectSettings.bot.send_message(
            chat_id=message.from_user.id,
            text="Выберите дату начала:",
            reply_markup=generate_calendar_markup(date_obj.year, date_obj.month)
        )
        await state.update_data(msg_id=msg.message_id, type_operation="clients")
        await state.set_state(DateSelection.start_date)


@admin_rt.message(Command("send_all"), private_chat)
async def send_message_all(message: Message, state: FSMContext):
    """Формат: /send_all start_id end_id *Текст. Отправляет текст пользователям начиная с пользователя start_id
     и заканчивая пользователем (end_id минус start_id)"""
    await state.clear()
    logger.info("Функция send_message_all Активирована!")
    if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
        logger.info(f"if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids: {message.from_user.id in ProjectSettings.bot.settings.l_admin_ids}")
        logger.info(f"{ProjectSettings.bot.settings.bool_sending_active=}")
        if ProjectSettings.bot.settings.bool_sending_active is False:
            logger.info(f"if ProjectSettings.bot.settings.bool_sending_active is False {ProjectSettings.bot.settings.bool_sending_active=}")
            txt = message.text.replace('/send_all ', '')
            msg = txt.split(" ", maxsplit=2)
            if len(msg) == 2:
                if msg[0].isdigit() and msg[1].isdigit():
                    start_id, end_id = int(msg[0]), int(msg[1])
                    limit = end_id - start_id + 1
                    if limit <= 300:
                        await state.set_state(AdminState.choose_newsletter_type)
                        msg = await ProjectSettings.bot.send_message(
                            message.from_user.id,
                            "Введите тип рассылки",
                            reply_markup=get_choose_media_type_keyboard()
                        )
                        await state.update_data(
                            i_msg_id=msg.message_id,
                            start_id=start_id,
                            limit=limit,
                            type_operation="send_all"
                        )
                    else:
                        await ProjectSettings.bot.send_message(
                            chat_id=message.from_user.id,
                            text="Рассылку возможно сделать максимум на 300 человек"
                        )
                else:
                    await ProjectSettings.bot.send_message(
                        chat_id=message.from_user.id,
                        text=(
                            "Формат команды:\n"
                            "/send_all 1 50\n"
                            "Введите целочисленные границы диапазона!"
                        )
                    )
            else:
                await ProjectSettings.bot.send_message(message.from_user.id, "Формат команды:\n/send_all 1 50")
        else:
            logger.info("admin_commands.py:168 send_message_all Другая рассылка уже активирована!")
            # await ProjectSettings.bot.send_message(message.from_user.id, "Другая рассылка уже активна, подождите!")
    else:
        logger.info("У пользователя не достаточно прав!")
        await ProjectSettings.bot.send_message(chat_id=message.from_user.id, text="Не достаточно прав!")


@admin_rt.message(Command("get_chat"))
async def get_chat_handler(message: Message):
    logger.info(f"get_chat_handler {message.chat.id=}")
    await ProjectSettings.bot.send_message(message.chat.id, text=f"{message.chat.id}")


@admin_rt.message(Command("del_me"), private_chat)
async def del_me_command_handler(message: Message, session: AsyncSession):
    try:
        if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
            if len(user_id := message.text.replace("/del_me", "")) > 0 and user_id.isdigit():
                await session.execute(sqltext(f"CALL rm_from_db({message.from_user.id})"))
                await session.commit()
                await write_log_info(
                    "Администратор удалил из базы пользователя",
                    {
                        log_i_user_id: message.from_user.id,
                        "admin": standart_user_arguments(message),
                        "user_id_to_delete": int(user_id)
                    }
                )
                await ProjectSettings.bot.send_message(message.from_user.id, "Вы удалили из базы пользователя")
            else:
                await session.execute(sqltext(f"CALL rm_from_db({message.from_user.id})"))
                await session.commit()
                await write_log_info(
                    "Администратор удалил себя из базы",
                    {
                        log_i_user_id: message.from_user.id,
                        "admin": standart_user_arguments(message)
                    }
                )
                await ProjectSettings.bot.send_message(message.from_user.id, "Вы удалены из базы")
    except Exception as exc:
        await session.rollback()
        await write_log_error(exc, {log_i_user_id: message.from_user.id, "admin": standart_user_arguments(message)})


@admin_rt.message(Command("admin"))
async def admin_state_activate_message_handler(message: Message, state: FSMContext):
    if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
        await state.set_state(AdminState.admin)
        await state.update_data(is_in_admin_mode=True)
        await ProjectSettings.bot.send_message(message.from_user.id, "Режим администратора активирован!")


@admin_rt.message(Command("block"), private_chat)
async def block_user_handler(message: Message, session: AsyncSession):
    if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
        s_user_id = message.text.replace("/block ", "")
        if len(s_user_id) > 0 and s_user_id.isdigit():
            await save_to_t_disallowed_users(int(s_user_id), None, session)
            await ProjectSettings.bot.send_message(message.from_user.id, "Пользователь заблокирован")
        elif len(s_user_id) > 0 and "@" in s_user_id:
            await save_to_t_disallowed_users(None, s_user_id.replace("@", ""), session)
            await ProjectSettings.bot.send_message(message.from_user.id, "Пользователь заблокирован")
        else:
            await ProjectSettings.bot.send_message(
                chat_id=message.from_user.id,
                text=(
                    "Формат команды\n\n"
                    "По ИД:\n"
                    "/block 123456\n\n"
                    "По юзернейм:\n"
                    "/block @юзернейм"
                )
            )

@admin_rt.message(Command("unblock"), private_chat)
async def unblock_user_handler(message: Message, session: AsyncSession):
    if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
        s_user_id = message.text.replace("/unblock ", "")
        if len(s_user_id) > 0 and s_user_id.isdigit():
            await remove_user_from_disallowed_user(int(s_user_id), None, session)
            await ProjectSettings.bot.send_message(message.from_user.id, "Пользователь разблокирован")
        elif len(s_user_id) > 0 and "@" in s_user_id:
            await remove_user_from_disallowed_user(None, s_user_id.replace("@", ""), session)
            await ProjectSettings.bot.send_message(message.from_user.id, "Пользователь разблокирован")
        else:
            await ProjectSettings.bot.send_message(
                chat_id=message.from_user.id,
                text=(
                    "Формат команды\n\n"
                    "По ИД:\n"
                    "/unblock 123456\n\n"
                    "По юзернейм:\n"
                    "/unblock @юзернейм"
                )
            )


@admin_rt.message(Command("dt_send_all"), private_chat)
async def dt_send_all_command_handler(message: Message, state: FSMContext):
    await state.clear()
    if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
        if ProjectSettings.bot.settings.bool_sending_active is False:
            date_obj = datetime.now()
            msg = await ProjectSettings.bot.send_message(
                chat_id=message.from_user.id,
                text="Выберите дату начала:",
                reply_markup=generate_calendar_markup(date_obj.year, date_obj.month)
            )
            await state.update_data(msg_id=msg.message_id, type_operation="dt_send_all")
            await state.set_state(DateSelection.start_date)
        else:
            await ProjectSettings.bot.send_message(message.from_user.id, "Другая рассылка уже активна!")


@admin_rt.callback_query(AdminState.choose_newsletter_type, F.data.startswith("dt_send_"))
async def choose_newsletter_type_btn_handler(callback: CallbackQuery, state: FSMContext):
    s_type, s_state = callback.data.replace("dt_send_", "").split("|", 1)
    await ProjectSettings.bot.delete_message(callback.from_user.id, callback.message.message_id)
    if s_type != ContentType.TEXT:
        await ProjectSettings.bot.send_message(
            callback.from_user.id,
            f"Вы выбрали: {dict_russian_content_types[s_type]}\nОтправьте {dict_russian_content_types[s_type]}",
            reply_markup=get_cancel_newsletter()
        )
        await state.set_state(s_state)
    else:
        await state.update_data(i_link_counter=1, dict_newsletter_links={})
        await state.set_state(AdminState.newsletter_links)
        await ProjectSettings.bot.send_message(
            chat_id=callback.from_user.id,
            text="Отправьте ссылку, которую хотите вставить в 1 кнопку",
            reply_markup=get_pass_newsletter_links_input_keyboard()
        )


@admin_rt.message(AdminState.photo_newsletter_type, F.content_type == ContentType.PHOTO)
async def send_photo_handler(message: Message, state: FSMContext):
    photo_file_id = message.photo[-1].file_id
    await state.update_data(
        s_file_id=photo_file_id,
        s_content_type=ContentType.PHOTO,
        i_link_counter=1,
        dict_newsletter_links={}
    )
    await state.set_state(AdminState.newsletter_links)
    await ProjectSettings.bot.send_message(
        chat_id=message.from_user.id,
        text="Отправьте ссылку, которую хотите вставить в 1 кнопку",
        reply_markup=get_pass_newsletter_links_input_keyboard()
    )


@admin_rt.message(AdminState.video_newsletter_type, F.content_type == ContentType.VIDEO)
async def send_video_handler(message: Message, state: FSMContext):
    video_file_id = message.video.file_id
    await state.update_data(
        s_file_id=video_file_id,
        s_content_type=ContentType.VIDEO,
        i_link_counter=1,
        dict_newsletter_links={}
    )
    await state.set_state(AdminState.newsletter_links)
    await ProjectSettings.bot.send_message(
        chat_id=message.from_user.id,
        text="Отправьте ссылку, которую хотите вставить в 1 кнопку",
        reply_markup=get_pass_newsletter_links_input_keyboard()
    )


@admin_rt.message(AdminState.video_note_newsletter_type, F.content_type == ContentType.VIDEO_NOTE)
async def send_video_note_handler(message: Message, state: FSMContext):
    video_note_file_id = message.video_note.file_id
    await state.update_data(
        s_file_id=video_note_file_id,
        s_content_type=ContentType.VIDEO_NOTE,
        i_link_counter=1,
        dict_newsletter_links={}
    )
    await state.set_state(AdminState.newsletter_links)
    await ProjectSettings.bot.send_message(
        chat_id=message.from_user.id,
        text="Отправьте ссылку, которую хотите вставить в 1 кнопку",
        reply_markup=get_pass_newsletter_links_input_keyboard()
    )


@admin_rt.message(AdminState.document_newsletter_type, F.content_type == ContentType.DOCUMENT)
async def send_document_handler(message: Message, state: FSMContext):
    document_file_id = message.document.file_id
    await state.update_data(
        s_file_id=document_file_id,
        s_content_type=ContentType.DOCUMENT,
        i_link_counter=1,
        dict_newsletter_links={}
    )
    await state.set_state(AdminState.newsletter_links)
    await ProjectSettings.bot.send_message(
        chat_id=message.from_user.id,
        text="Отправьте ссылку, которую хотите вставить в 1 кнопку",
        reply_markup=get_pass_newsletter_links_input_keyboard()
    )


@admin_rt.message(AdminState.audio_newsletter_type, F.content_type == ContentType.AUDIO)
async def send_audio_handler(message: Message, state: FSMContext):
    audio_file_id = message.audio.file_id
    await state.update_data(
        s_file_id=audio_file_id,
        s_content_type=ContentType.AUDIO,
        i_link_counter=1,
        dict_newsletter_links={}
    )
    await state.set_state(AdminState.newsletter_links)
    await ProjectSettings.bot.send_message(
        chat_id=message.from_user.id,
        text="Отправьте ссылку, которую хотите вставить в 1 кнопку",
        reply_markup=get_pass_newsletter_links_input_keyboard()
    )


@admin_rt.message(AdminState.voice_newsletter_type, F.content_type == ContentType.VOICE)
async def send_voice_handler(message: Message, state: FSMContext):
    voice_file_id = message.voice.file_id
    await state.update_data(
        s_file_id=voice_file_id,
        s_content_type=ContentType.VOICE,
        i_link_counter=1,
        dict_newsletter_links={}
    )
    await state.set_state(AdminState.newsletter_links)
    await ProjectSettings.bot.send_message(
        chat_id=message.from_user.id,
        text="Отправьте ссылку, которую хотите вставить в 1 кнопку",
        reply_markup=get_pass_newsletter_links_input_keyboard()
    )


@admin_rt.message(AdminState.newsletter_links, F.text)
async def newsletter_links_message_handler(message: Message, state: FSMContext):
    await ProjectSettings.bot.delete_previous_messages(message.from_user.id)
    dict_data = await state.get_data()
    if is_url_correct(message.text):
        dict_data = await state.update_data(s_current_link=message.text)
        await state.set_state(AdminState.newsletter_link_title)
        await ProjectSettings.bot.send_message(
            message.from_user.id,
            f"Отправьте надпись на кнопке, которое хотите вставить в {dict_data['i_link_counter']} кнопку",
            reply_markup=get_pass_newsletter_links_input_keyboard()
        )
    else:
        await ProjectSettings.bot.send_message(
            chat_id=message.from_user.id,
            text=f"Отправьте ссылку, которую хотите вставить в {dict_data['i_link_counter']} кнопку",
            reply_markup=get_pass_newsletter_links_input_keyboard()
        )


@admin_rt.message(AdminState.newsletter_link_title, F.text)
async def newsletter_link_title_message_handler(message: Message, state: FSMContext):
    await ProjectSettings.bot.append_message_id_to_delete_list(message.from_user.id, message.message_id)
    await ProjectSettings.bot.delete_previous_messages(message.from_user.id)
    dict_data = await state.get_data()
    dict_data["dict_newsletter_links"][dict_data["s_current_link"]] = message.text
    dict_data = await state.update_data(
        dict_newsletter_links=dict_data["dict_newsletter_links"],
        i_link_counter=dict_data["i_link_counter"]+1
    )
    await state.set_state(AdminState.newsletter_links)
    await ProjectSettings.bot.send_message(
        chat_id=message.from_user.id,
        text=f"Отправьте ссылку, которую хотите вставить в {dict_data['i_link_counter']} кнопку",
        reply_markup=get_pass_newsletter_links_input_keyboard()
    )


@admin_rt.callback_query(AdminState.newsletter_link_title, F.data == "pass_newsletter_links_input")
@admin_rt.callback_query(AdminState.newsletter_links, F.data == "pass_newsletter_links_input")
async def pass_newsletter_links_input_btn_handler(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminState.newsletter_text)
    await ProjectSettings.bot.delete_message(callback.from_user.id, callback.message.message_id)
    await ProjectSettings.bot.send_message(callback.from_user.id, "Отправьте текст к сообщению")


@admin_rt.message(AdminState.newsletter_text, F.text)
async def input_text_to_newsletter(message: Message, state: FSMContext, session: AsyncSession):
    await state.set_state(None)
    await ProjectSettings.bot.delete_previous_messages(message.from_user.id)
    dict_data = await state.update_data(s_text=message.text)
    if len(message.text) > 0 and dict_data["type_operation"] == "dt_send_all":
        start_date =  datetime.strptime(dict_data.get("start_date"), "%d.%m.%Y")
        end_date = datetime.strptime(dict_data["end_date"], '%Y-%m-%d %H:%M:%S')
        l_users = await get_users_by_date_range_for_newsletter(start_date, end_date, session)
        asyncio.create_task(send_newsletter(message.from_user.id, dict_data, l_users, session))
    elif dict_data["type_operation"] == "send_all":
        logger.info("admin_commands.py:108 send_message_all Рассылка активирована!")
        subq = (
            select(
                models_registrator.t_users.i_user_id,
                func.min(models_registrator.t_users.id).label('min_id')
            ).group_by(
                models_registrator.t_users.i_user_id
            ).subquery()
        )
        result = await session.execute(
            select(
                subq.c.i_user_id.label("i_user_id"),
                subq.c.min_id.label("id")
            ).order_by(
                subq.c.min_id
            ).offset(
                dict_data["start_id"]-1
            ).limit(
                dict_data["limit"])
            )
        asyncio.create_task(send_newsletter(message.from_user.id, dict_data, result.all(), session))
    else:
        await ProjectSettings.bot.send_message(message.from_user.id, "Длина сообщений должна быть больше 0")


@admin_rt.callback_query(F.data == "cancel_newsletter")
async def cancel_newsletter_btn_handler(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await ProjectSettings.bot.delete_message(callback.from_user.id, callback.message.message_id)


@admin_rt.message(F.content_type == ContentType.PHOTO, private_chat)
async def get_photo_file_id(message: Message):
    if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
        await ProjectSettings.bot.send_message(message.from_user.id, str(message.photo[-1].file_id))


@admin_rt.message(F.content_type == ContentType.VOICE, private_chat)
async def get_voice_file_id(message: Message):
    if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
        await ProjectSettings.bot.send_message(message.from_user.id, str(message.voice.file_id))


@admin_rt.message(F.content_type == ContentType.VIDEO, private_chat)
async def get_video_file_id(message: Message):
    if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
        await ProjectSettings.bot.send_message(message.from_user.id, str(message.video.file_id))


@admin_rt.message(F.content_type == ContentType.VIDEO_NOTE, private_chat)
async def get_video_note_file_id(message: Message):
    if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
        await ProjectSettings.bot.send_message(message.from_user.id, str(message.video_note.file_id))


@admin_rt.message(F.content_type == ContentType.AUDIO, private_chat)
async def get_audio_file_id(message: Message):
    if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
        await ProjectSettings.bot.send_message(message.from_user.id, str(message.from_user.id,message.audio.file_id))


@admin_rt.message(F.content_type == ContentType.DOCUMENT, private_chat)
async def get_document_file_id(message: Message):
    if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
        await ProjectSettings.bot.send_message(message.from_user.id, str(message.document.file_id))


# @admin_rt.message(F.new_chat_members)
# async def delete_group_message_new_chat_memebers(message: Message):
#     await ProjectSettings.bot.delete_message(message.chat.id, message.message_id)
#     await write_log_info("Удалено сообщение о вступлении | уходе из группы")


# @admin_rt.message(F.left_chat_member)
# async def delete_group_message_left_chat_members(message: Message):
#     await ProjectSettings.bot.delete_message(message.chat.id, message.message_id)
#     await write_log_info("Удалено сообщение об уходе из группы")


@unknown_message_rt.message(F.text, private_chat)
async def unknown_private_message_handler(message: Message, state: FSMContext):
    if message.reply_to_message and message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
        end_id = message.reply_to_message.text.find('\n')
        user_id = message.reply_to_message.text[3:end_id]
        txt_to_user = "Сообщение от администратора:\n\n" + message.text
        try:
            await ProjectSettings.bot.send_message(chat_id=user_id, text=txt_to_user)
            await ProjectSettings.bot.send_message(message.from_user.id, f"Доставлено {user_id}")
        except Exception as exc:
            await send_plain_text_to_admin(
                f"id:{user_id}\n\n"
                f"{str(exc).replace('Telegram server says - Forbidden: bot was blocked by the user', 'Пользователь заблокировал бота!'
                ).replace('Telegram server says - Bad Request: chat not found', 'Пользователь с таким id не найден! ')}"
            )
    elif message.forward_from_chat:
        logger.info(
            f"Сообщение переслано от пользователя {message.from_user.id}"
            f"Чат {message.forward_from_chat.first_name}"
            f"id={message.forward_from_chat.id}"
        )
        if message.from_user.id in ProjectSettings.bot.settings.l_admin_ids:
            await ProjectSettings.bot.send_message(
                chat_id=message.from_user.id,
                text=f"{message.forward_from_chat.id}",
                save_message=False
            )
    else:
        bool_is_admin = await state.get_value("is_in_admin_mode")
        for chat in ProjectSettings.bot.settings.l_admin_ids:
            if message.from_user.id == chat and bool_is_admin is True:
                pass
            else:
                try:
                    await ProjectSettings.bot.send_message(
                        chat_id=chat,
                        text=(
                            f"id:{message.from_user.id}\n"
                            f"@{message.from_user.username}\n"
                            f"Сообщение:\n{message.text}"
                        ),
                        save_message=False)
                except Exception as e:
                    logger.error(e)
