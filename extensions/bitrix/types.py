class Bitrix24FieldsBodyGenerator:
    @staticmethod
    def generate(
        TITLE: str = None,
        NAME: str = None,
        SOURCE_ID: str | None = None,
        CATEGORY_ID: str | None = None,
        PHONE: list[dict] | None = None,
        EMAIL: list[dict] | None = None,
        CURRENCY_ID: str | None = "RUB",
        OPPORTUNITY: int | None = 0,
        ASSIGNED_BY_ID: int | None = 1,
        OPENED: str | None = "Y",
        STATUS_ID: str | None = "NEW",
        ADDITION_FIELDS: dict | None = None
    ) -> dict:
        dict_fields: dict = {
            "TITLE": TITLE,
            "NAME": NAME,
            "SOURCE_ID": SOURCE_ID,
            "CATEGORY_ID": CATEGORY_ID,
            "PHONE": PHONE,
            "EMAIL": EMAIL,
            "CURRENCY_ID": CURRENCY_ID,
            "OPPORTUNITY": OPPORTUNITY,
            "ASSIGNED_BY_ID": ASSIGNED_BY_ID,
            "OPENED": OPENED,
            "STATUS_ID": STATUS_ID
        }
        l_keys_for_del: list[str] = []
        for key, value in dict_fields.items():
            if value is None:
                l_keys_for_del.append(key)
        for key in l_keys_for_del:
            dict_fields.pop(key)
        if isinstance(ADDITION_FIELDS, dict):
            dict_fields.update(ADDITION_FIELDS)

        return dict_fields

    @staticmethod
    def generate_phone_field(
        *v_in_l_phones
    ) -> list[dict[str, str]]:
        l_dict_phones: list[dict[str, str]] = []
        
        for s_phone_number in v_in_l_phones:
            dict_phone: dict[str, str] = {
                "VALUE": str(s_phone_number),
                "VALUE_TYPE": "WORK"
            }
            l_dict_phones.append(dict_phone)
        return l_dict_phones

    @staticmethod
    def generate_email_field(
        *v_in_l_emails
    ) -> list[dict[str, str]]:
        l_dict_emails: list[dict[str, str]] = []
        
        for s_phone_number in v_in_l_emails:
            dict_email: dict[str, str] = {
                "VALUE": str(s_phone_number),
                "VALUE_TYPE": "WORK"
            }
            l_dict_emails.append(dict_email)
        return l_dict_emails


class Bitrix24UrlManager(Bitrix24FieldsBodyGenerator):
    def __init__(self, base_url: str):
        self.base_url = base_url

    def crm_lead_add(self) -> str:
        return f"{self.base_url}/crm.lead.add.json"

    def crm_lead_update(self, lead_id: int) -> str:
        return f"{self.base_url}/crm.lead.update.json?id={lead_id}"

    def crm_lead_get(self) -> str:
        return f"{self.base_url}/crm.lead.get.json"

    def crm_lead_fields(self) -> str:
        return f"{self.base_url}/crm.lead.fields.json"

    def crm_status_list(self) -> str:
        return f"{self.base_url}/crm.status.list"

    def crm_deal_list(self) -> str:
        return f"{self.base_url}/crm.deal.list"

    def crm_contact_update(self, contact_id: int) -> str:
        return f"{self.base_url}/crm.contact.update.json?ID={contact_id}"

    def crm_deal_update(self, deal_id: int) -> str:
        return f"{self.base_url}/crm.deal.update.json?ID={deal_id}"

    def crm_deal_get(self) -> str:
        return f"{self.base_url}/crm.deal.get.json"

    def crm_contact_get(self, contact_id: int) -> str:
        return f"{self.base_url}/crm.contact.get.json?ID={contact_id}"

