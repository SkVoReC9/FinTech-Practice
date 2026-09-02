from decimal import Decimal

from pydantic import BaseModel

from src.contract.models import ContractStatus


class ContractOut(BaseModel):
    id: str
    application_id: str
    client_id: str
    product_id: str
    amount: Decimal
    term: int
    term_unit: str
    annual_rate: Decimal
    status: ContractStatus
    remaining_principal: Decimal = Decimal("0.00")
    unpaid_interest: Decimal = Decimal("0.00")
    last_payment_at: str | None = None

    model_config = {"from_attributes": True}
