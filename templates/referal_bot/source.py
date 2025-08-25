class REFERAL_TEXTS:
    CHOOSE_OUTPUT_TYPE = "CHOOSE_OUTPUT_TYPE"
    "Текст предложения выбрать куда вывести средства"
    
    BALANCE_ZERO = "BALANCE_ZERO"
    "Текст с сообщением что баланс равен 0"
    
    BALANCE_NOT_ENOUGHT = "BALANCE_NOT_ENOUGHT"
    "Текст о том что баланс меньше чем тот что хочет вывести пользователь"
    
    AWAITING_ADMINISTRATOR_MONEY_OUTPUT_RESPONSE = "AWAITING_ADMINISTRATOR_MONEY_OUTPUT_RESPONSE"
    "Текст с просьбой ожидать ответ администратора"
    
    AWAITING_ADMINISTRATOR_CONFIRM_AGREEMENT_RESPONSE = "AWAITING_ADMINISTRATOR_CONFIRM_AGREEMENT_RESPONSE"
    "Текст с просьбой ожидать ответ администратора по поводу подтверждения договорва"

    APPROVED_AGREEMENT_USER = "APPROVED_AGREEMENT_USER"
    "Текст который выводится когда администратор отказывает в подтверждении договора"
    
    REJECTED_AGREEMENT_USER = "REJECTED_AGREEMENT_USER"
    "Текст который выводится когда администратор отказывает в подтверждении договора"
    
    WRONG_BALANCE_NUMBER = "WRONG_BALANCE_NUMBER"
    "Текст о том что пользователь ввел не корректное число для вывода"
    
    APPROVED_OUTPUT_USER = "APPROVED_OUTPUT_USER"
    "Текст который отправится пользователю когда администратор одобрит вывод"
    
    REJECTED_OUTPUT = "REJECTED_OUTPUT"
    "Текст который отправится пользователю когда администратор отказал в выводе"
    
    USER_CANCEL_OUTPUT_TEXT_TO_USER = "USER_CANCEL_OUTPUT_TEXT_TO_USER"
    "Текст который отправится пользователю когда он отменяет вывод средств"


approve_money_output_key = lambda i_user_id: f"{i_user_id}_money_admin_messages"
