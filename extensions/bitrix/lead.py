import subprocess
import requests
import json

from ...message_utils import send_plain_text_to_admin

from ...custom_logger import write_log_error, write_log_info, logger


# Send data to bitrix url:
async def send_data_to_bitrix(
    v_in_s_webhook_url: str,
    v_in_s_source_id: str,
    v_in_s_agent_info_field_id: str,
    v_in_s_category_id: int,
    dict_referal_data: dict[str, str],
    dict_sponsor_data:dict={},
    TITLE="FROMTG"
) -> int:
    try:
        s_name = dict_referal_data.get('s_name')
        s_name = s_name.replace('\n', '').replace('\r', '').replace('\t', '') if s_name else ''

        s_gb_name = dict_referal_data.get('s_gb_name', '')
        s_gb_name = s_gb_name.replace('\n', '').replace('\r', '').replace('\t', '') if s_gb_name else ''

        s_phone_number = dict_referal_data.get('s_phone_number')
        s_phone_number = s_phone_number.replace('\n', '').replace('\r', '').replace('\t', '') if s_phone_number else ''

        s_email = dict_referal_data.get('s_email') if dict_referal_data.get("s_email") else "empty@example.com" # исправлено 's_email' на 'email'
        s_email = s_email.replace('\n', '').replace('\r', '').replace('\t', '') if s_email else ''
        
        AGENT_INFO = f""
        if dict_sponsor_data != {} and dict_sponsor_data is not None:
            AGENT_INFO = (
                f"i_user_id:{dict_referal_data['i_user_id']},"
                f"i_parent_id:{dict_sponsor_data.get('i_user_id')},"
                f"s_name:{dict_sponsor_data.get('s_name')},"
                f"s_phone_number:{dict_sponsor_data.get('s_phone_number')}"
            )
        curl_command = f"""curl -v -X POST -H "Content-type: application/json" -d '{{
          "fields": {{
            "TITLE": "{TITLE}",
            "NAME": "{s_name} {s_gb_name}",
            "STATUS_ID": "NEW",
            "OPENED": "Y",
            "ASSIGNED_BY_ID": 1,
            "CURRENCY_ID": "RUB",
            "SOURCE_ID": "{v_in_s_source_id}",
            "CATEGORY_ID": {v_in_s_category_id},
            "OPPORTUNITY": 0,
            "PHONE": [{{ "VALUE": "{s_phone_number}", "VALUE_TYPE": "WORK" }}],
            "EMAIL": [{{ "VALUE": "{s_email}", "VALUE_TYPE": "WORK" }}],
            "{v_in_s_agent_info_field_id}": "{AGENT_INFO}"
          }},
          "params": {{
            "REGISTER_SONET_EVENT": "Y"
          }}
        }}' '{v_in_s_webhook_url}'"""
        await write_log_info(
            f"Сформированный curl",
            {
                "data": {
                    "s_name": s_name,
                    "s_gb_name": s_gb_name,
                    "s_email": s_email,
                    "s_phone_number": s_phone_number
                },
                "curl": curl_command
            })
        response = subprocess.check_output(curl_command, shell=True)
        response_json = json.loads(response)
        await write_log_info("Ответ от bitrix", {"response_json": dict(response_json)})

        if response_json.get('error_description'):
            await write_log_error(
                f"Ошибка CRM при создании лида",
                {
                    "data": {
                        "s_name": s_name,
                        "s_gb_name": s_gb_name,
                        "s_email": s_email,
                        "s_phone_number": s_phone_number
                    },
                    "error": response_json.get('error_description'),
                    "curl": curl_command
                }
            )
            await send_plain_text_to_admin(f"Ошибка CRM при создании лида: {response_json.get('error_description')}")
            return -1
        else:
            leadcard_id = int(response_json.get("result"))
            return leadcard_id
    except Exception as exc:
        await write_log_error(exc, {"dict_referal_data": dict_referal_data, "dict_sponsor_data": dict_sponsor_data})


async def update_leadcard_in_bitrix(
    v_in_s_webhook_url: str,
    v_in_s_source_id: str,
    v_in_s_leadhistory_field_id: str,
    dict_referal_data: dict,
    v_in_i_leadcard_id: int,
    v_in_s_lead_history:str=""
):
    try:
        s_name = dict_referal_data.get('s_name')
        s_name = s_name.replace('\n', '').replace('\r', '').replace('\t', '') if s_name else ''

        s_gb_name = dict_referal_data.get('s_gb_name')
        s_gb_name = s_gb_name.replace('\n', '').replace('\r', '').replace('\t', '') if s_gb_name else ''

        s_phone_number = dict_referal_data.get('s_phone_number')
        s_phone_number = s_phone_number.replace('\n', '').replace('\r', '').replace('\t', '') if s_phone_number else ''

        s_email = dict_referal_data.get('s_email') if dict_referal_data.get("s_email") else "empty@example.com" # исправлено 's_email' на 'email'
        s_email = s_email.replace('\n', '').replace('\r', '').replace('\t', '') if s_email else ''

        curl_command = f"""curl -v -X POST -H "Content-type: application/json" -d '{{
            "fields": {{
              "TITLE": "FROMTG",
              "NAME": "{s_name} {s_gb_name}",
              "STATUS_ID": "NEW",
              "OPENED": "Y",
              "SOURCE_ID": "{v_in_s_source_id}",
              "OPPORTUNITY": 0,
              "PHONE": [{{ "VALUE": "{s_phone_number}", "VALUE_TYPE": "WORK" }}],
              "EMAIL": [{{ "VALUE": "{s_email}", "VALUE_TYPE": "WORK" }}],
              "{v_in_s_leadhistory_field_id}": "{v_in_s_lead_history}"
            }},
            "params": {{
              "REGISTER_SONET_EVENT": "Y"
            }}
          }}' '{v_in_s_webhook_url}?id={v_in_i_leadcard_id}'"""
        await write_log_info(
            f"Сформированный curl",
            {
                "data": {
                    "s_name": s_name,
                    "s_gb_name": s_gb_name,
                    "s_email": s_email,
                    "s_phone_number": s_phone_number,
                    "i_leadcard_id": v_in_i_leadcard_id
                },
                "curl": curl_command
            }
        )

        if v_in_i_leadcard_id == -1:
            await send_plain_text_to_admin(f"Ошибка CRM при обновлении лида. Карточка не была создана и не может быть обновлена")
        else:
            response = subprocess.check_output(curl_command, shell=True)
            response_json = json.loads(response)
            await write_log_info(
                "Ответ от bitrix",
                {
                    "bitrix_response": dict(response_json),
                    "sended_data": {
                        "s_name": s_name,
                        "s_gb_name": s_gb_name,
                        "s_email": s_email,
                        "s_phone_number": s_phone_number,
                        "i_leadcard_id": v_in_i_leadcard_id
                    }
                }
            )
    except Exception as exc:
        await write_log_error(
            exc,
            {
                "webhook_url": v_in_s_webhook_url,
                "leadcard_id": v_in_i_leadcard_id,
                "leadhistory": v_in_s_lead_history,
                "leadhistory_id": v_in_s_leadhistory_field_id,
                "referal_data": str(dict_referal_data)
            }
        )


async def update_field_in_bitrix(
    v_in_s_webhook_url: str,
    v_in_s_field_id: str,
    v_in_s_value: str
):
    try:
        curl_command = f"""curl -v -X POST -H "Content-type: application/json" -d '{{
            "fields": {{
              "{v_in_s_field_id}": "{v_in_s_value}"
            }},
            "params": {{
              "REGISTER_SONET_EVENT": "Y"
            }}
          }}' '{v_in_s_webhook_url}'"""
        await write_log_info(
            f"Сформированный curl",
            {
                "data": {
                    "webhook_url": v_in_s_webhook_url
                },
                "curl": curl_command
            }
        )

        response = subprocess.check_output(curl_command, shell=True)
        response_json = json.loads(response)
        await write_log_info(
            "Ответ от bitrix",
            {
                "bitrix_response": dict(response_json),
                "webhook_url": v_in_s_webhook_url
            }
        )
    except Exception as exc:
        await write_log_error(
            exc,
            {
                "webhook_url": v_in_s_webhook_url,
                "field_id": v_in_s_field_id,
                "value": v_in_s_value
            }
        )


def get_leadcard_data(
    v_in_leadcard_id: int,
    v_in_s_webhook_url: str    
) -> dict:
    try:
        curl_command = f"""curl -v -X POST -H "Content-type: application/json" -d '{{
                "id": "{v_in_leadcard_id}",
                "params": {{
                "REGISTER_SONET_EVENT": "Y"
                }}
            }}' '{v_in_s_webhook_url}'"""
            
        response = subprocess.check_output(curl_command, shell=True)
        response_json = json.loads(response)
        dict_leadcard = dict(response_json.get("result"))
        return dict_leadcard
    except Exception as exc:
        logger.error(exc)
        return {}


def get_lead_fields_data_from_bitrix(
    v_in_s_wehook_url: str
) -> dict:
    """Выводит в консоль ID и название всех полей у LEAD"""
    response = requests.post(v_in_s_wehook_url)
    js = dict(response.json().get("result"))
    return js


def get_sources_data_from_bitrix(
    v_in_s_wehook_url: str
):
    response = requests.post(v_in_s_wehook_url)
    js = response.json().get("result")
    return js
