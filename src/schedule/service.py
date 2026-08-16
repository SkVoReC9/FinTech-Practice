import uuid
from decimal import Decimal

from src.schedule.models import InstallmentStatus, ScheduleItemModel
from src.schedule.repo import ScheduleRepo
from src.schedule.schemas import ScheduleItemOut
from src.shared.annuity import PeriodUnit, build_annuity_schedule
from src.shared.decimal_utils import money, to_decimal
from src.shared.errors import NotFoundError


class ScheduleService:
    def __init__(self, repo: ScheduleRepo):
        self.repo = repo

    def create_for_contract(
        self,
        *,
        contract_id: str,
        principal: Decimal,
        annual_rate: Decimal,
        periods: int,
        unit: PeriodUnit,
    ) -> list[ScheduleItemOut]:
        rows = build_annuity_schedule(principal, annual_rate, periods, unit)
        items = [
            ScheduleItemModel(
                id=str(uuid.uuid4()),
                contract_id=contract_id,
                period_number=row["period_number"],
                payment_amount=str(row["payment_amount"]),
                principal_amount=str(row["principal_amount"]),
                interest_amount=str(row["interest_amount"]),
                remaining_balance=str(row["remaining_balance"]),
                paid_amount="0.00",
                status=InstallmentStatus.PENDING.value,
            )
            for row in rows
        ]
        return [self._to_out(item) for item in self.repo.add_many(items)]

    def list_for_contract(self, contract_id: str) -> list[ScheduleItemOut]:
        items = self.repo.list_by_contract(contract_id)
        if not items:
            raise NotFoundError(
                f"Schedule for contract {contract_id} not found",
                code="schedule_not_found",
            )
        return [self._to_out(item) for item in items]

    def apply_payment(self, contract_id: str, amount: Decimal) -> ScheduleItemModel:
        item = self.repo.next_open_item(contract_id)
        if item is None:
            from src.shared.errors import ConflictError

            raise ConflictError("No open installments to pay", code="no_open_installments")

        amount = money(amount)
        due = money(to_decimal(item.payment_amount) - to_decimal(item.paid_amount))
        if amount <= 0:
            from src.shared.errors import ValidationAppError

            raise ValidationAppError("Payment amount must be positive", code="invalid_payment_amount")
        if amount > due:
            from src.shared.errors import ValidationAppError

            raise ValidationAppError(
                f"Payment exceeds remaining due {due}",
                code="payment_exceeds_due",
            )

        new_paid = money(to_decimal(item.paid_amount) + amount)
        item.paid_amount = str(new_paid)
        if new_paid == to_decimal(item.payment_amount):
            item.status = InstallmentStatus.PAID.value
        else:
            item.status = InstallmentStatus.PARTIALLY_PAID.value
        return self.repo.save(item)

    def all_paid(self, contract_id: str) -> bool:
        items = self.repo.list_by_contract(contract_id)
        return bool(items) and all(i.status == InstallmentStatus.PAID.value for i in items)

    @staticmethod
    def _to_out(item: ScheduleItemModel) -> ScheduleItemOut:
        return ScheduleItemOut(
            id=item.id,
            contract_id=item.contract_id,
            period_number=item.period_number,
            payment_amount=to_decimal(item.payment_amount),
            principal_amount=to_decimal(item.principal_amount),
            interest_amount=to_decimal(item.interest_amount),
            remaining_balance=to_decimal(item.remaining_balance),
            paid_amount=to_decimal(item.paid_amount),
            status=InstallmentStatus(item.status),
        )
