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

    model_config = {"from_attributes": True}
