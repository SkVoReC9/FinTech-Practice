from decimal import Decimal

from pydantic import BaseModel, Field


class PaymentCreate(BaseModel):
    amount: Decimal = Field(gt=0)


class PaymentOut(BaseModel):
    id: str
    contract_id: str
    schedule_item_id: str
    amount: Decimal
    contract_status: str
    installment_status: str

    model_config = {"from_attributes": True}
