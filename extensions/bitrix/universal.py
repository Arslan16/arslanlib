import aiohttp
import json

from ...core import (
    write_log_info,
    write_log_error,
    send_plain_text_to_admin
)


async def send_data_to_bitrix(
    v_in_dict_fields: dict,
    v_in_s_webhook_url: str
):
    data = {
        "fields": v_in_dict_fields,
        "params": {
            "REGISTER_SONET_EVENT": "Y"
        }
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                v_in_s_webhook_url,
                json=data,
                headers={"Content-type": "application/json"}
            ) as response:
                response_text = await response.text()
                response_json = json.loads(response_text)
                
                # Логирование ответа
                await write_log_info("Ответ от bitrix", {"response_json": dict(response_json)})

                # Обработка ошибки
                if response_json.get('error_description'):
                    await send_plain_text_to_admin(f"Ошибка CRM при создании лида: {response_json.get('error_description')}")
                    return -1
                else:
                    leadcard_id = int(response_json.get("result"))
                    return leadcard_id

    except json.JSONDecodeError as exc:
        await write_log_error(exc, {"response_text": response_text, "fields": v_in_dict_fields, "webhook_url": v_in_s_webhook_url})
        await send_plain_text_to_admin(f"Ошибка формата ответа от CRM: {str(exc)}")
        return -1
    except aiohttp.ClientError as exc:
        await write_log_error(exc, {"fields": v_in_dict_fields, "webhook_url": v_in_s_webhook_url})
        await send_plain_text_to_admin(f"Сетевая ошибка при обращении к CRM: {str(exc)}")
        return -1
    except Exception as exc:
        await write_log_error(exc, {"fields": v_in_dict_fields, "webhook_url": v_in_s_webhook_url})
        await send_plain_text_to_admin(f"Неожиданная ошибка: {str(exc)}")
        return -1

# Использование
# leadcard_id = await send_webhook()