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
    due_date: str | None = None
    fine_amount: Decimal = Decimal("0.00")
    penalty_amount: Decimal = Decimal("0.00")
    remaining_due: Decimal = Decimal("0.00")
    overdue: bool = False
    penalty_accrued_through: str | None = None
    overdue_since: str | None = None

    model_config = {"from_attributes": True}
