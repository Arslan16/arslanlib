class Bitrix24UrlManager:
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

