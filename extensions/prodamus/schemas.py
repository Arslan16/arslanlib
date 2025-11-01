from pydantic import BaseModel as BasePydanticModel


class SubscriptionPydanticModel(BasePydanticModel):
    id: str
    type: str | None = None
    active: str | None = None
    action_code: str | None = None
    error: str | None = None
    notification_code: str | None = None
    date_next_payment: str | None = None


class WebhookDataPydanticModel(BasePydanticModel):
    order_id: str
    order_num: str | None
    sum: str | None = None
    domain: str
    customer_phone: str | None = None
    customer_email: str | None = None
    subscription: SubscriptionPydanticModel
    payment_init: str | None = None
