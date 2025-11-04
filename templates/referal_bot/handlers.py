from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from sqlalchemy.ext.asyncio import AsyncSession

from ...init_settings import ProjectSettings
from ...custom_logger import (
    logger,
    log_i_user_id,
    user,
    write_log_info,
    standart_user_arguments
)
from ...message_utils import send_message_to_admin
from ...database_utils import get_message_value, get_client
from ...utils import private_chat

from .states import MoneyOutputState
from .database_utils import get_client_balance, update_client_balance
from .keyboards import get_back_to_profile_keyboard, get_cancel_money_output_keyboard
from .source import REFERAL_TEXTS, approve_money_output_key
from .message_utils import send_money_output_request_to_admin


money_output_rt = Router()


@money_output_rt.callback_query(F.data == "get_money")
async def get_money_btn_handler(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession
):
    logger.info("get_money_btn_handler")
    await ProjectSettings.bot.delete_previous_messages(callback.from_user.id)
    await state.set_state(MoneyOutputState.get_payments)
    i_balance = await get_client_balance(callback.from_user.id, session)
    if i_balance > 0:
        # Старый код который запрашивал способ вывода
        #s_choose_output_type = await get_message_value(REFERAL_TEXTS.CHOOSE_OUTPUT_TYPE, session)
        # await ProjectSettings.bot.send_message(
        #     chat_id=callback.from_user.id,
        #     text=s_choose_output_type,
        #     reply_markup=get_choose_money_output_keyboard()
        # )

        # Новый код который по умолчанию подразумевает вывод в XTR
        await state.set_state(MoneyOutputState.get_payments)
        await ProjectSettings.bot.send_message(callback.from_user.id, "Укажите сумму:")
        await send_message_to_admin("Пользователь нажал кнопку 'Получить выплаты'. Предложено ввести метод", callback)
        await write_log_info(
            "Пользователь нажал 'Получить выплаты'. Предложено ввести метод",
            {
                log_i_user_id: callback.from_user.id,
                user: standart_user_arguments(callback),
                "i_balance": i_balance
            }
        )
    else:
        await write_log_info(
            "Пользователь нажал 'Получить выплаты'. Баланс 0",
            {
                log_i_user_id: callback.from_user.id,
                user: standart_user_arguments(callback)
            }
        )
        s_balance_zero = await get_message_value(REFERAL_TEXTS.BALANCE_ZERO, session)
        await ProjectSettings.bot.send_message(callback.from_user.id, s_balance_zero, reply_markup=get_back_to_profile_keyboard())


# @money_output_rt.callback_query(MoneyOutputState.choose_money_output_type, F.data.contains("output_type"))
# async def output_type_btn_handler(callback: CallbackQuery, state: FSMContext):
#     await ProjectSettings.bot.delete_previous_messages(callback.from_user.id)
#     await state.set_state(MoneyOutputState.get_payments)
#     money_output_type = callback.data.replace("output_type_", "")
#     money_output_for_admin = "На карту" if money_output_type == "cash" else "В счет договора"
#     await write_log_info(
#         "Пользователь выбрал метод",
#         {
#             log_i_user_id : callback.from_user.id,
#             user: standart_user_arguments(callback),
#             "money_output_type": money_output_for_admin
#         }
#     )
#     await state.update_data(money_output_for_admin=money_output_for_admin)
#     await ProjectSettings.bot.send_message(callback.from_user.id, "Укажите сумму:")
#     await send_message_to_admin(f"Пользователь выбрал способ вывода - {money_output_for_admin}", callback)


@money_output_rt.message(private_chat, MoneyOutputState.get_payments, F.text)
async def get_sum_of_payments(
    message: Message,
    state: FSMContext,
    session: AsyncSession
):
    dict_data = await state.get_data()
    await ProjectSettings.bot.delete_previous_messages(message.from_user.id)
    await ProjectSettings.bot.append_message_id_to_delete_list(message.from_user.id, message.message_id)
    if message.text.isdigit():
        client = await get_client(message.from_user.id, session)
        if int(message.text) <= client.i_balance\
        and int(message.text) != 0\
        and client.i_balance != 0:
            await state.set_state(None)
            await write_log_info(
                "Пользователь ввел сумму, которую хочет вывести",
                {
                    log_i_user_id : message.from_user.id,
                    user: standart_user_arguments(message),
                    "i_sum": message.text
                }
            )
            await send_message_to_admin("Пользователь ввел сумму, которую хочет вывести", message)
            s_await_administrator_response = await get_message_value(
                v_in_s_name=REFERAL_TEXTS.AWAITING_ADMINISTRATOR_MONEY_OUTPUT_RESPONSE,
                v_in_session=session
            )
            sended_msg = await ProjectSettings.bot.send_message(
                chat_id=message.from_user.id,
                text=s_await_administrator_response,
                save_message=False,
                reply_markup=get_cancel_money_output_keyboard()
            )
            await send_money_output_request_to_admin(
                v_in_message=message,
                v_in_client=client,
                v_in_s_output_type=dict_data.get("money_output_for_admin"),
                v_in_i_message_id=sended_msg.message_id
            )
        else:
            await send_message_to_admin("Пользователь ввел сумму, превышающую его баланс", message)
            await write_log_info(
                "Пользователь ввел сумму, превышающую его баланс",
                {
                    log_i_user_id : message.from_user.id,
                    user: standart_user_arguments(message),
                    "sum": message.text
                }
            )
            s_balance_not_enought = await get_message_value(
                v_in_s_name=REFERAL_TEXTS.BALANCE_NOT_ENOUGHT,
                v_in_session=session
            )
            await ProjectSettings.bot.send_message(
                chat_id=message.from_user.id,
                text=s_balance_not_enought,
                reply_markup=get_back_to_profile_keyboard()
            )
    else:
        await send_message_to_admin(f"Пользователь ввел некорректную сумму вывода - '{message.text}' ", message)
        s_wrong_balance_number = await get_message_value(
            v_in_s_name=REFERAL_TEXTS.WRONG_BALANCE_NUMBER,
            v_in_session=session
        )
        await ProjectSettings.bot.send_message(
            chat_id=message.from_user.id,
            text=s_wrong_balance_number,
            reply_markup=get_back_to_profile_keyboard()
        )


@money_output_rt.callback_query(F.data.startswith("approve_money_output_"))
async def approve_money_output(
    callback: CallbackQuery,
    session: AsyncSession
):
    l_data = callback.data.replace("approve_money_output_", "").split("_")
    i_quantity, i_user_id, i_user_message_id = int(l_data[-3]), int(l_data[-2]), int(l_data[-1])
    await update_client_balance(i_user_id, -1*abs(i_quantity), session)
    await write_log_info(
        "Администратор одобрил вывод",
        {
            log_i_user_id: callback.from_user.id,
            "admin": standart_user_arguments(callback),
            "i_client_id": i_user_id
        }
    )
    await ProjectSettings.bot.send_message(
        chat_id=callback.from_user.id,
        text=f"Вы одобрили клиенту {i_user_id} вывод средств в размере {i_quantity}"
    )
    s_approved_money_output = await get_message_value(
        v_in_s_name=REFERAL_TEXTS.APPROVED_OUTPUT_USER,
        v_in_session=session)
    await ProjectSettings.bot.send_message(
        i_user_id,
        s_approved_money_output,
        reply_markup=get_back_to_profile_keyboard()
    )
    await ProjectSettings.bot.delete_messages_from_different_users(approve_money_output_key(i_user_id))
    await ProjectSettings.bot.delete_message(i_user_id, i_user_message_id)


@money_output_rt.callback_query(F.data.startswith("reject_money_output_"))
async def refuse_money_output(
    callback: CallbackQuery,
    session: AsyncSession
):
    l_data = callback.data.replace("approve_money_output_", "").split("_")
    i_quantity, i_user_id, i_user_message_id = int(l_data[-3]), int(l_data[-2]), int(l_data[-1])
    await write_log_info(
        "Администратор отклонил запрос на вывод",
        {
            log_i_user_id: callback.from_user.id,
            "admin": standart_user_arguments(callback),
            "i_client_id": i_user_id
        }
    )
    await ProjectSettings.bot.send_message(
        chat_id=callback.from_user.id,
        text=f"Вы отказали клиенту {i_user_id} вывод средств в размере {i_quantity}"
    )
    s_rejected_output = await get_message_value(
        v_in_s_name=REFERAL_TEXTS.REJECTED_OUTPUT,
        v_in_session=session
    )
    await ProjectSettings.bot.send_message(
        chat_id=i_user_id,
        text=s_rejected_output,
        reply_markup=get_back_to_profile_keyboard()
    )
    await ProjectSettings.bot.delete_messages_from_different_users(approve_money_output_key(i_user_id))
    await ProjectSettings.bot.delete_message(i_user_id, i_user_message_id)


@money_output_rt.callback_query(F.data == "cancel_money_output")
async def cancel_money_output(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession
):
    await state.clear()
    await ProjectSettings.bot.delete_messages_from_different_users(approve_money_output_key(callback.from_user.id))
    await ProjectSettings.bot.delete_message(callback.from_user.id, callback.message.message_id)
    await send_message_to_admin("Отменил запрос на вывод средств", callback)
    await write_log_info(
        "Отменил запрос на вывод средств",
        {
            log_i_user_id: callback.from_user.id,
            user: standart_user_arguments(callback)
        }
    )
    s_user_cancel_output = await get_message_value(
        v_in_s_name=REFERAL_TEXTS.USER_CANCEL_OUTPUT_TEXT_TO_USER,
        v_in_session=session
    )
    await ProjectSettings.bot.send_message(
        chat_id=callback.from_user.id,
        text=s_user_cancel_output,
        reply_markup=get_back_to_profile_keyboard()
    )
