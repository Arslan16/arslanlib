import subprocess
import requests
import json

from ...core import write_log_error, write_log_info


async def get_crm_deal_list(
    v_in_i_leadcard_id: int,
    v_in_s_webhook_crm_deal_list: str
) -> dict:
    try:
        curl_command = f"""curl -X POST -H "Content-Type: application/json" -d '{{
        "filter": {{"LEAD_ID": "{v_in_i_leadcard_id}"}},
        "select": ["LEAD_ID", "CONTACT_ID"]
        }}' '{v_in_s_webhook_crm_deal_list}'
        """
        response = subprocess.check_output(curl_command, shell=True)
        response_json = json.loads(response)
        await write_log_info(
            "Ответ от вебхука crm.deal.list",
            {
                "response": response_json,
                "webhook": v_in_s_webhook_crm_deal_list,
                "leadcard_id": v_in_i_leadcard_id
            }
        )
        result = response_json.get("result")
        i_id: int = int(result[0].get("ID"))
        i_contact_id: int = int(result[0].get("CONTACT_ID"))
        return {"ID": i_id, "CONTACT_ID": i_contact_id}
    except Exception as exc:
        await write_log_error(
            exc,
            {
                "webhook": v_in_s_webhook_crm_deal_list,
                "leadcard_id": v_in_i_leadcard_id
            })

# Send data to bitrix url:
async def send_data_to_bitrix(
    v_in_s_webhook_url: str,
    v_in_dict_referal_data: dict[str, str],
    v_in_dict_sponsor_data: dict = {},
    v_in_title="FROMTG",
    v_in_source_id: str = "",
    v_in_agent_info_field_id: str = ""
) -> dict:
    """
    return {"LEAD_ID": int, "CONTACT_ID": int} if success\n
    return {"LEAD_ID": -1, "ID": -1, "CONTACT_ID": -1} if Exception or TEST_TOKEN
    """
    try:
        s_name = v_in_dict_referal_data.get('s_name')
        s_name = s_name.replace('\n', '').replace('\r', '').replace('\t', '') if s_name else ''

        s_gb_name = v_in_dict_referal_data.get('s_gb_name')
        s_gb_name = s_gb_name.replace('\n', '').replace('\r', '').replace('\t', '') if s_gb_name else ''

        s_phone_number = v_in_dict_referal_data.get('s_phone_number')
        s_phone_number = s_phone_number.replace('\n', '').replace('\r', '').replace('\t', '') if s_phone_number else ''

        s_email = v_in_dict_referal_data.get('s_email') if v_in_dict_referal_data.get("s_email") else ''
        s_email = s_email.replace('\n', '').replace('\r', '').replace('\t', '') if s_email else ''

        i_category_id = v_in_dict_referal_data.get("i_category_id")

        s_agent_info = ""
        if v_in_dict_sponsor_data != {}:
            s_agent_info = (
                f"i_user_id:{v_in_dict_referal_data['i_user_id']},"
                f"i_parent_id:{v_in_dict_sponsor_data.get('i_user_id')},"
                f"s_name:{v_in_dict_sponsor_data.get('s_name')},"
                f"s_phone_number:{v_in_dict_sponsor_data.get('s_phone_number')}"
            )
            print(f"send_data_to_bitrix {s_agent_info=}")

        curl_command = f"""curl -v -X POST -H "Content-type: application/json" -d '{{
          "fields": {{
            "TITLE": "{v_in_title}",
            "NAME": "{s_name} {s_gb_name}",
            "STATUS_ID": "NEW",
            "OPENED": "Y",
            "ASSIGNED_BY_ID": 1,
            "CURRENCY_ID": "RUB",
            "SOURCE_ID": "{v_in_source_id}",
            "CATEGORY_ID": {i_category_id},
            "OPPORTUNITY": 0,
            "PHONE": [{{ "VALUE": "{s_phone_number}", "VALUE_TYPE": "WORK" }}],
            "EMAIL": [{{ "VALUE": "{s_email}", "VALUE_TYPE": "WORK" }}],
            "{v_in_agent_info_field_id}": "{s_agent_info}"
          }},
          "params": {{
            "REGISTER_SONET_EVENT": "Y"
          }}
        }}' '{v_in_s_webhook_url}'"""

        await write_log_info(
            "Отправленный запрос",
            {
                "command": curl_command,
                "sended_data": {
                    "s_name": s_name,
                    "s_gb_name": s_gb_name,
                    "s_phone_number": s_phone_number,
                    "s_email": s_email
                },
                "sponsor_data": v_in_dict_sponsor_data,
                "i_category_id": i_category_id
            }
        )
        # if bot.token == BOT_TOKEN or bot.token == TEST_TOKEN:
        response = subprocess.check_output(curl_command, shell=True)
        response_json = dict(json.loads(response))
        await write_log_info(
            "Ответ от битрикса",
            {
                "response": response_json
            }
        )
        i_leadcard_id = int(response_json.get("result"))
        dict_deal_data = get_crm_deal_list(i_leadcard_id)
        dict_deal_data["LEAD_ID"] = i_leadcard_id
        return dict_deal_data
    except Exception as exc:
        await write_log_error(
            exc,
            {
                "sended_data": {
                    "s_name": s_name,
                    "s_gb_name": s_gb_name,
                    "s_phone_number": s_phone_number,
                    "s_email": s_email
                },
                "sponsor_data": v_in_dict_sponsor_data,
                "i_category_id": i_category_id
            }
        )
        return {"LEAD_ID": -1, "ID": -1, "CONTACT_ID": -1}


async def update_contact_in_bitrix(
    v_in_s_webhook_url: str,
    v_in_dict_referal_data: dict,
    v_in_contact_id
):
    try:
        s_phone_number = v_in_dict_referal_data.get("s_phone_number")
        s_name = v_in_dict_referal_data.get("s_name")
        s_gb_name = v_in_dict_referal_data.get("s_gb_name")
        curl_command = f"""curl -v -X POST -H "Content-type: application/json" -d '{{
            "fields": {{
              "NAME": "{s_name} {s_gb_name}",
              "PHONE": [{{ "VALUE": "{s_phone_number}", "VALUE_TYPE": "WORK" }}]
            }},
            "params": {{
              "REGISTER_SONET_EVENT": "Y"
            }}
          }}' '{v_in_s_webhook_url}?ID={v_in_contact_id}'"""
        await write_log_info(
            f"Сформированный Курл {curl_command}",
            {
                "sended_data": {
                    "s_name": s_name,
                    "s_gb_name": s_gb_name,
                    "s_phone_number": s_phone_number
                }
            }
        )
        # if bot.token == BOT_TOKEN or bot.token == TEST_TOKEN:
        update_result = subprocess.check_output(curl_command, shell=True)
        await write_log_info(
            "Ответ от битрикс",
            {
                "sended_data": {
                    "s_name": s_name,
                    "s_gb_name": s_gb_name,
                    "s_phone_number": s_phone_number
                },
                "response": json.loads(update_result)
            }
        )
    except Exception as exc:
        await write_log_error(
            exc,
            {
                "sended_data": v_in_dict_referal_data
            }
        )


async def update_deal_in_bitrix(
    v_in_s_webhook_url: str,
    dict_referal_data: dict,
    v_in_i_deal_id,
    dict_sponsor_data: dict = {},
    v_in_s_lead_history:str="",
    v_in_s_source_id: int | str = "",
    v_in_s_lead_history_id: int | str = "",
    v_in_agent_info_field_id: str = ""
):
    try:
        s_name = dict_referal_data.get('s_name')
        s_gb_name = dict_referal_data.get('s_gb_name')
        s_phone_number = dict_referal_data.get('s_phone_number')
        s_email = dict_referal_data.get('s_email') if dict_referal_data.get("s_email") else ""
        s_agent_info = ""
        if dict_sponsor_data != {} and isinstance(dict_sponsor_data, dict):
            s_agent_info = (
                f"i_user_id:{dict_referal_data['i_user_id']},"
                f"i_parent_id:{dict_sponsor_data.get('i_user_id')},"
                f"s_name:{dict_sponsor_data.get('s_name')},"
                f"s_phone_number:{dict_sponsor_data.get('s_phone_number')}"
            )
            print(f"update_leadcard_in_bitrix {s_agent_info=}")
        curl_command = f"""curl -v -X POST -H "Content-type: application/json" -d '{{
            "fields": {{
              "TITLE": "FROMTG",
              "SOURCE_ID": "{v_in_s_source_id}",
              "{v_in_s_lead_history_id}": "{v_in_s_lead_history}",
              "{v_in_agent_info_field_id}": "{s_agent_info}"
            }},
            "params": {{
              "REGISTER_SONET_EVENT": "Y"
            }}
          }}' '{v_in_s_webhook_url}?ID={v_in_i_deal_id}'"""
        await write_log_info(
            "Сформированный курл на обновление",
            {
                "sended_data": {
                    "s_name": s_name,
                    "s_gb_name": s_gb_name,
                    "s_phone_number": s_phone_number,
                    "s_email": s_email
                },
                "command": curl_command
            }
        )
        update_result = subprocess.check_output(curl_command, shell=True)
        response_json = dict(json.loads(update_result))
        await write_log_info(
            "Ответ от битрикс",
            {
                "sended_data": {
                    "s_name": s_name,
                    "s_gb_name": s_gb_name,
                    "s_phone_number": s_phone_number,
                    "s_email": s_email
                },
                "response": response_json,
                "command": curl_command
            }
        )
    except Exception as exc:
        await write_log_error(
            exc,
            {
                "sended_data": {
                    "s_name": s_name,
                    "s_gb_name": s_gb_name,
                    "s_phone_number": s_phone_number,
                    "s_email": s_email
                }
            }
        )


async def get_deal_data(
    v_in_s_webhook_url: str,
    v_in_deal_id: int
) -> dict:
    try:
        curl_command = f"""curl -v -X POST -H "Content-type: application/json" -d '{{
                "id": "{v_in_deal_id}",
                "params": {{
                "REGISTER_SONET_EVENT": "Y"
                }}
            }}' '{v_in_s_webhook_url}/crm.deal.get.json'"""
        response = subprocess.check_output(curl_command, shell=True)
        response_json = json.loads(response)
        dict_leadcard = dict(response_json.get("result"))
        await write_log_info(
            "Данные сделки от битрикс",
            {
                "response_json": response_json,
                "command": curl_command,
            }
        )
        return dict_leadcard
    except Exception as exc:
        await write_log_error(
            exc,
            {
                "v_in_deal_id": v_in_deal_id
            }
        )


async def get_contact_data(
    v_in_contact_id: int,
    v_in_s_webhook_url: str
) -> dict:
    try:
        curl_command = f"""curl -v -X POST -H "Content-type: application/json"\
            '{v_in_s_webhook_url}?id={v_in_contact_id}'"""

        response = subprocess.check_output(curl_command, shell=True)
        response_json = json.loads(response)
        await write_log_info(
            "Запрос на данные контакта",
            {
                "response_json": response_json,
                "v_in_contact_id": v_in_contact_id
            }
        )
        dict_leadcard = dict(response_json.get("result"))
        return dict_leadcard
    except Exception as exc:
        await write_log_error(exc, {"v_in_contact_id": v_in_contact_id})


def print_lead_fields_data_from_bitrix(
    v_in_s_webhook_url: str
):
    """Выводит в консоль ID и название всех полей у LEAD"""
    url = f"{v_in_s_webhook_url}/crm.lead.fields.json"
    response = requests.post(url)
    js = dict(response.json().get("result"))
    for key, value in js.items():
      print(f"{key} : listLabel={value.get('listLabel')} TITLE={value.get('title')}\n")


def print_deal_fields_data_from_bitrix(
    v_in_s_webhook_url: str
):
    """Выводит в консоль ID и название всех полей у LEAD"""
    url = f"{v_in_s_webhook_url}/crm.deal.fields.json"
    response = requests.post(url)
    js = dict(response.json().get("result"))
    with open("deal_fields.txt", "w+") as file:
      for key, value in js.items():
        st = (f"{key} : listLabel={value.get('listLabel')} TITLE={value.get('title')}\n")
        file.write(st)


def print_sources_data_from_bitrix(
    v_in_s_webhook_url: str
):
    url = f"{v_in_s_webhook_url}/crm.status.list"
    response = requests.post(url)
    js = response.json().get("result")
    for item in js:
        print(f"NAME='{item.get('NAME')}' STATUS_ID={item.get('STATUS_ID')}")
        print("")
