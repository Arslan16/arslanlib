import hmac
import hashlib
import re

from fastapi import Request
from urllib.parse import quote_plus

from ...custom_logger import write_log_error, write_log_info
from .schemas import WebhookDataPydanticModel


def parse_nested_form(data: dict) -> dict:
    """
    Преобразует ключи вида 'subscription[profile_id]' в вложенные словари.
    """

    nested = {}
    subscription = {}

    for key, value in data.items():
        match = re.match(r"subscription\[(.+?)\]", key)
        if match:
            sub_key = match.group(1)
            subscription[sub_key] = value
        else:
            nested[key] = value

    # если хоть одно поле собрано — добавляем в словарь
    if subscription:
        nested["subscription"] = subscription

    # возвращаем обратно в исходный вид
    return nested


def php_build_query(data, prefix=None):
    """
    Рекурсивно строит строку как http_build_query в PHP.
    """
    items = []
    for k, v in sorted(data.items()):
        key = f"{prefix}[{k}]" if prefix else k
        if isinstance(v, dict):
            items.append(php_build_query(v, prefix=key))
        else:
            items.append(f"{key}={quote_plus(str(v))}")
    return "&".join(items)


async def verify_prodamus_signature(request: Request, api_key: str) -> bool:
    """
    Проверяет HMAC подпись от Prodamus.
    request: объект FastAPI Request
    api_key: ваш секретный ключ Prodamus
    """
    form = await request.form()
    form_dict = dict(form)

    # формируем payload как PHP http_build_query
    payload = php_build_query(form_dict).encode("utf-8")

    existsing_sign = request.headers.get("Sign")
    if not existsing_sign:
        return False

    expected_sign = hmac.new(
        api_key.encode("utf-8"),
        payload,
        hashlib.sha256
    ).hexdigest()

    result = hmac.compare_digest(expected_sign, existsing_sign)
    if result is True:
        await write_log_info("Подпись совпала!", {
            "ip_adress": request.client.host,
            "sign": existsing_sign,
            "expected_sign": expected_sign,
            "form_data": form_dict
        })
    else:
        await write_log_error("Неверная подпись от Prodamus", {
            "ip_adress": request.client.host,
            "sign": existsing_sign,
            "expected_sign": expected_sign,
            "form_data": form_dict
        })
    return result


def is_valid_webhook(
    v_in_s_domain: str,
    v_in_request: Request
) -> bool:
    return v_in_s_domain == "cashsalim.payform.ru"\
       and v_in_request.headers.get("Sign") is not None


async def prodamus_form_to_pydantic(v_in_request: Request) -> WebhookDataPydanticModel | None:
    try:
        form = await v_in_request.form()
        dict_form = dict(form)
        await write_log_info("Вебхук от Prodamus", {"data": dict_form})
        dict_data = parse_nested_form(dict_form)
        return WebhookDataPydanticModel(**dict_data)
    except Exception as exc:
        await write_log_error(exc)
