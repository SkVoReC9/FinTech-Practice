from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class PaymentCreate(BaseModel):
    amount: Decimal = Field(gt=0)


class PaymentFromBalanceIn(BaseModel):
    amount: Decimal = Field(gt=0)
    user_id: str


class PaymentOut(BaseModel):
    id: str
    contract_id: str
    schedule_item_id: str
    amount: Decimal
    contract_status: str
    installment_status: str

    model_config = {"from_attributes": True}


class EarlyRepaymentQuoteOut(BaseModel):
    remaining_principal: Decimal
    unpaid_interest: Decimal
    max_amount: Decimal
    last_payment_at: str | None
    as_of: date


class EarlyRepaymentIn(BaseModel):
    amount: Decimal = Field(gt=0)
    user_id: str
    as_of: date | None = None


class EarlyRepaymentOut(BaseModel):
    payment: PaymentOut
    remaining_principal: Decimal
    unpaid_interest: Decimal
    interest_paid: Decimal
    principal_paid: Decimal
