import calendar
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ContentType
from loguru import logger

from .states import AdminState


def generate_calendar_markup(year, month) -> InlineKeyboardMarkup:
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    # Добавляем строку с текущим месяцем и годом
    header = f"{calendar.month_name[month]} {year}"
    header_button = InlineKeyboardButton(text=header, callback_data="ignore")
    keyboard.inline_keyboard.append([header_button])
    # Добавляем строку с днями недели
    days_of_week = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
    keyboard.inline_keyboard.append([InlineKeyboardButton(text=day, callback_data="ignore") for day in days_of_week])
    # Получаем дни месяца
    month_days = calendar.monthcalendar(year, month)
    for week in month_days:
        row = []
        for day in week:
            if day == 0:
                row.append(InlineKeyboardButton(text=" ", callback_data="ignore"))
            else:
                row.append(InlineKeyboardButton(text=str(day), callback_data=f"day_{day}_{month}_{year}"))
        # Добавляем строку с днями месяца
        keyboard.inline_keyboard.append(row)
    # Добавляем кнопки навигации
    prev_month = month - 1
    next_month = month + 1
    prev_year = year
    next_year = year
    if prev_month == 0:
        prev_month = 12
        prev_year -= 1
    if next_month == 13:
        next_month = 1
        next_year += 1
    prev_button = InlineKeyboardButton(
        text="<<",
        callback_data=f"change_month_{prev_year}_{prev_month}"
    )
    next_button = InlineKeyboardButton(
        text=">>",
        callback_data=f"change_month_{next_year}_{next_month}"
    )
    keyboard.inline_keyboard.append([prev_button, next_button])
    return keyboard


def get_cancel_newsletter():
    cancel_btn = InlineKeyboardButton(
        text="Отменить",
        callback_data="cancel_newsletter"
    )
    ikb_markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [cancel_btn]
        ]
    )
    return ikb_markup


def get_choose_media_type_keyboard():
    photo_btn = InlineKeyboardButton(
        text="Фото",
        callback_data=f"dt_send_{ContentType.PHOTO.value}|{AdminState.photo_newsletter_type.state}"
    )
    video_btn = InlineKeyboardButton(
        text="Видео",
        callback_data=f"dt_send_{ContentType.VIDEO.value}|{AdminState.video_newsletter_type.state}"
    )
    video_note_btn = InlineKeyboardButton(
        text="Видеосообщение",
        callback_data=f"dt_send_{ContentType.VIDEO_NOTE.value}|{AdminState.video_note_newsletter_type.state}"
    )
    voice_btn = InlineKeyboardButton(
        text="Голосовое",
        callback_data=f"dt_send_{ContentType.VOICE.value}|{AdminState.voice_newsletter_type.state}"
    )
    document_btn = InlineKeyboardButton(
        text="Документ/Файл",
        callback_data=f"dt_send_{ContentType.DOCUMENT.value}|{AdminState.document_newsletter_type.state}"
    )
    audio_btn = InlineKeyboardButton(
        text="Аудио",
        callback_data=f"dt_send_{ContentType.AUDIO.value}|{AdminState.audio_newsletter_type.state}"
    )
    text_btn  = InlineKeyboardButton(
        text="Текст",
        callback_data=f"dt_send_{ContentType.TEXT.value}|{AdminState.text_newsletter_type.state}"
    )
    cancel_btn = InlineKeyboardButton(
        text="Отменить",
        callback_data="cancel_newsletter"
    )

    ikb_markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [photo_btn],
            [video_btn],
            [video_note_btn],
            [voice_btn],
            [document_btn],
            [audio_btn],
            [text_btn],
            [cancel_btn]
        ]
    )
    return ikb_markup


def get_confirm_keyboard():
    confirm_btn = InlineKeyboardButton(
        text="Подтвердить",
        callback_data="confirm_newsletter"
    )
    reject_btn = InlineKeyboardButton(
        text="Отменить",
        callback_data="cancel_newsletter"
    )
    ikb_markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [confirm_btn],
            [reject_btn]
        ]
    )
    return ikb_markup


def get_pass_newsletter_links_input_keyboard():
    pass_btn = InlineKeyboardButton(
        text="Оставить пустым",
        callback_data="pass_newsletter_links_input"
    )
    ikb_markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [pass_btn]
        ]
    )
    return ikb_markup


def get_keyboard_with_urls_to_newsletter(v_in_dict_links_titles: dict[str, str]):
    logger.debug(f"get_keyboard_with_urls_to_newsletter {v_in_dict_links_titles=}")
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=title, url=link)
        ] for link, title in v_in_dict_links_titles.items()
    ])

