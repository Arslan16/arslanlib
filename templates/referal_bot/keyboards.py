from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


get_money_output_btn = InlineKeyboardButton(text="💵Получить выплаты", callback_data="get_money")
"Кнопка, которая и запускает весь процесс вывода средств. Может быть добавлена в любую inline клавиатуру"


def get_money_output_keyboard():
    ikb_markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                get_money_output_btn
            ]
        ]
    )
    return ikb_markup


def get_choose_money_output_keyboard() -> InlineKeyboardMarkup:
    cash_btn = InlineKeyboardButton(
        text="На карту",
        callback_data="output_type_cash"
    )
    deal_btn = InlineKeyboardButton(
        text="В счёт договора",
        callback_data="output_type_deal"
    )
    ikb_markkup = InlineKeyboardMarkup(
        inline_keyboard=[
            [cash_btn],
            [deal_btn]
        ]
    )
    return ikb_markkup


def get_cancel_money_output_keyboard() -> InlineKeyboardMarkup:
    cancel_btn = InlineKeyboardButton(
        text="Отмена",
        callback_data="cancel_money_output"
    )
    ikb_markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [cancel_btn]
        ]
    )
    return ikb_markup


def get_back_to_profile_keyboard() -> InlineKeyboardMarkup:
    profile_btn = InlineKeyboardButton(
        text="Назад",
        callback_data="back_to_profile"
    )
    ikb_markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [profile_btn]
        ]
    )
    return ikb_markup


def get_money_output_admin_approve_keyboard(
    v_in_quantity: int,
    v_in_user_id: int,
    v_in_i_message_id: int
) -> InlineKeyboardMarkup:
    approve_btn = InlineKeyboardButton(
        text="Подтвердить",
        callback_data=f"approve_money_output_{v_in_quantity}_{v_in_user_id}_{v_in_i_message_id}"
    )
    refuse_btn = InlineKeyboardButton(
        text="Отказать",
        callback_data=f"reject_money_output_{v_in_quantity}_{v_in_user_id}_{v_in_i_message_id}"
    )
    ikb_markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [approve_btn],
            [refuse_btn]
        ]
    )
    return ikb_markup
