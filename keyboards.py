import calendar
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, KeyboardButton, ReplyKeyboardMarkup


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
    prev_button = InlineKeyboardButton(text="<<", callback_data=f"change_month_{prev_year}_{prev_month}")
    next_button = InlineKeyboardButton(text=">>", callback_data=f"change_month_{next_year}_{next_month}")
    keyboard.inline_keyboard.append([prev_button, next_button])
    return keyboard


def get_cancel_newsletter():
    cancel_btn = InlineKeyboardButton(text="Отменить", callback_data="cancel_newsletter")
    ikb_markup = InlineKeyboardMarkup(inline_keyboard=[[cancel_btn]])
    return ikb_markup