from decimal import Decimal

from pydantic import BaseModel

from src.schedule.models import InstallmentStatus


class ScheduleItemOut(BaseModel):
    id: str
    contract_id: str
    period_number: int
    payment_amount: Decimal
    principal_amount: Decimal
    interest_amount: Decimal
    remaining_balance: Decimal
    paid_amount: Decimal
    status: InstallmentStatus

    model_config = {"from_attributes": True}
