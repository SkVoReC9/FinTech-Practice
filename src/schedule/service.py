import calendar
import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from src.schedule.models import InstallmentStatus, ScheduleItemModel
from src.schedule.repo import ScheduleRepo
from src.schedule.schemas import ScheduleItemOut
from src.shared.annuity import PeriodUnit, build_annuity_schedule, period_rate
from src.shared.decimal_utils import money, to_decimal
from src.shared.errors import NotFoundError

# Confirmed QA rules (RELEASE 0.1.15)
FINE_RATE = Decimal("0.05")  # 5% one-time on first OVERDUE
PENALTY_DAILY_RATE = Decimal("0.001")  # 0.1% per overdue day


def add_months(d: date, months: int) -> date:
    month = d.month - 1 + months
    year = d.year + month // 12
    month = month % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def due_date_for_period(
    start: date,
    period_number: int,
    unit: PeriodUnit,
    *,
    term_days: int | None = None,
) -> date:
    if unit == PeriodUnit.MONTH:
        return add_months(start, period_number)
    # DAY balloon: one payment due at end of term
    if term_days is not None:
        return start + timedelta(days=term_days)
    return start + timedelta(days=period_number)


def parse_iso_date(raw: str | None) -> date | None:
    if not raw:
        return None
    return date.fromisoformat(raw[:10])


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
        start_date: date | None = None,
    ) -> list[ScheduleItemOut]:
        start = start_date or datetime.now(UTC).date()
        rows = build_annuity_schedule(principal, annual_rate, periods, unit)
        term_days = periods if unit == PeriodUnit.DAY else None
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
                due_date=due_date_for_period(
                    start, row["period_number"], unit, term_days=term_days
                ).isoformat(),
                fine_amount="0.00",
                penalty_amount="0.00",
                penalty_accrued_through=None,
                overdue_since=None,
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

    def remaining_due(self, item: ScheduleItemModel) -> Decimal:
        return money(
            to_decimal(item.payment_amount)
            + to_decimal(getattr(item, "fine_amount", None) or "0")
            + to_decimal(getattr(item, "penalty_amount", None) or "0")
            - to_decimal(item.paid_amount)
        )

    def apply_payment(self, contract_id: str, amount: Decimal) -> ScheduleItemModel:
        item = self.repo.next_open_item(contract_id)
        if item is None:
            from src.shared.errors import ConflictError

            raise ConflictError("No open installments to pay", code="no_open_installments")

        amount = money(amount)
        due = self.remaining_due(item)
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
        if self.remaining_due(item) <= Decimal("0.00"):
            item.status = InstallmentStatus.PAID.value
            item.overdue_since = None
        elif self._is_past_due(item):
            item.status = InstallmentStatus.OVERDUE.value
        else:
            item.status = InstallmentStatus.PARTIALLY_PAID.value
        return self.repo.save(item)

    def all_paid(self, contract_id: str) -> bool:
        items = self.repo.list_by_contract(contract_id)
        return bool(items) and all(i.status == InstallmentStatus.PAID.value for i in items)

    def mark_open_paid(self, contract_id: str) -> ScheduleItemModel | None:
        """Mark all open installments paid (early close). Returns last touched item."""
        items = self.repo.list_by_contract(contract_id)
        last: ScheduleItemModel | None = None
        for item in items:
            if item.status == InstallmentStatus.PAID.value:
                continue
            due = self.remaining_due(item)
            item.paid_amount = str(money(to_decimal(item.paid_amount) + due))
            item.status = InstallmentStatus.PAID.value
            item.overdue_since = None
            last = self.repo.save(item)
        return last

    def rebuild_open_schedule(
        self,
        *,
        contract_id: str,
        remaining_principal: Decimal,
        unpaid_interest: Decimal,
        annual_rate: Decimal,
        unit: PeriodUnit,
        remaining_periods: int,
        due_date: date | None,
        as_of: date,
    ) -> ScheduleItemModel | None:
        """Replace open installments after early repayment reduced principal."""
        open_items = [
            i
            for i in self.repo.list_by_contract(contract_id)
            if i.status != InstallmentStatus.PAID.value
        ]
        # Preserve fines/penalties from the first open item (DAY balloon / next MONTH)
        fine = Decimal("0.00")
        penalty = Decimal("0.00")
        overdue_since = None
        penalty_through = None
        old_due: date | None = due_date
        if open_items:
            first = open_items[0]
            fine = to_decimal(first.fine_amount or "0")
            penalty = to_decimal(first.penalty_amount or "0")
            overdue_since = first.overdue_since
            penalty_through = first.penalty_accrued_through
            old_due = parse_iso_date(first.due_date) or due_date

        self.repo.delete_open_items(contract_id)

        if remaining_principal <= 0 and unpaid_interest <= 0:
            return None

        paid_count = sum(
            1
            for i in self.repo.list_by_contract(contract_id)
            if i.status == InstallmentStatus.PAID.value
        )

        if unit == PeriodUnit.DAY:
            days_left = 0
            if old_due is not None:
                days_left = max(0, (old_due - as_of).days)
            r = period_rate(annual_rate, PeriodUnit.DAY)
            future_int = money(remaining_principal * r * Decimal(days_left))
            interest = money(unpaid_interest + future_int)
            total = money(remaining_principal + interest)
            item = ScheduleItemModel(
                id=str(uuid.uuid4()),
                contract_id=contract_id,
                period_number=paid_count + 1,
                payment_amount=str(total),
                principal_amount=str(money(remaining_principal)),
                interest_amount=str(interest),
                remaining_balance="0.00",
                paid_amount="0.00",
                status=InstallmentStatus.PENDING.value,
                due_date=(old_due or as_of).isoformat(),
                fine_amount=str(fine),
                penalty_amount=str(penalty),
                penalty_accrued_through=penalty_through,
                overdue_since=overdue_since,
            )
            if overdue_since:
                item.status = InstallmentStatus.OVERDUE.value
            return self.repo.add_many([item])[0]

        periods = max(1, remaining_periods)
        rows = build_annuity_schedule(
            remaining_principal, annual_rate, periods, PeriodUnit.MONTH
        )
        # Fold unpaid accrued interest into the first installment
        items: list[ScheduleItemModel] = []
        for idx, row in enumerate(rows):
            payment = row["payment_amount"]
            interest = row["interest_amount"]
            principal_part = row["principal_amount"]
            if idx == 0 and unpaid_interest > 0:
                interest = money(interest + unpaid_interest)
                payment = money(payment + unpaid_interest)
            items.append(
                ScheduleItemModel(
                    id=str(uuid.uuid4()),
                    contract_id=contract_id,
                    period_number=paid_count + row["period_number"],
                    payment_amount=str(payment),
                    principal_amount=str(principal_part),
                    interest_amount=str(interest),
                    remaining_balance=str(row["remaining_balance"]),
                    paid_amount="0.00",
                    status=InstallmentStatus.PENDING.value,
                    due_date=due_date_for_period(
                        as_of, row["period_number"], PeriodUnit.MONTH
                    ).isoformat(),
                    fine_amount=str(fine) if idx == 0 else "0.00",
                    penalty_amount=str(penalty) if idx == 0 else "0.00",
                    penalty_accrued_through=penalty_through if idx == 0 else None,
                    overdue_since=overdue_since if idx == 0 else None,
                )
            )
            if idx == 0 and overdue_since:
                items[0].status = InstallmentStatus.OVERDUE.value
        return self.repo.add_many(items)[0]


    def _is_past_due(self, item: ScheduleItemModel, *, today: date | None = None) -> bool:
        due = parse_iso_date(getattr(item, "due_date", None))
        if due is None:
            return False
        return (today or datetime.now(UTC).date()) > due

    def accrue_overdue_charges(
        self,
        item: ScheduleItemModel,
        *,
        today: date | None = None,
    ) -> ScheduleItemModel:
        """Mark OVERDUE, apply one-time fine 5%, accrue 0.1%/day peni."""
        today = today or datetime.now(UTC).date()
        if item.status == InstallmentStatus.PAID.value:
            return item
        due = parse_iso_date(item.due_date)
        if due is None or today <= due:
            return item

        if not item.overdue_since:
            item.overdue_since = (due + timedelta(days=1)).isoformat()
            unpaid_base = money(
                max(
                    Decimal("0.00"),
                    to_decimal(item.payment_amount) - to_decimal(item.paid_amount),
                )
            )
            if to_decimal(item.fine_amount or "0") == Decimal("0.00") and unpaid_base > 0:
                item.fine_amount = str(money(unpaid_base * FINE_RATE))

        item.status = InstallmentStatus.OVERDUE.value

        # Accrue peni for each calendar day from overdue_since through today inclusive
        start = parse_iso_date(item.penalty_accrued_through)
        overdue_from = parse_iso_date(item.overdue_since) or (due + timedelta(days=1))
        if start is None:
            next_day = overdue_from
        else:
            next_day = start + timedelta(days=1)

        penalty = to_decimal(item.penalty_amount or "0")
        cursor = next_day
        while cursor <= today:
            outstanding = money(
                max(
                    Decimal("0.00"),
                    to_decimal(item.payment_amount)
                    + to_decimal(item.fine_amount or "0")
                    + penalty
                    - to_decimal(item.paid_amount),
                )
            )
            if outstanding > 0:
                penalty = money(penalty + outstanding * PENALTY_DAILY_RATE)
            cursor += timedelta(days=1)

        item.penalty_amount = str(penalty)
        item.penalty_accrued_through = today.isoformat()
        return self.repo.save(item)

    @staticmethod
    def _to_out(item: ScheduleItemModel) -> ScheduleItemOut:
        fine = to_decimal(getattr(item, "fine_amount", None) or "0")
        penalty = to_decimal(getattr(item, "penalty_amount", None) or "0")
        paid = to_decimal(item.paid_amount)
        remaining = money(to_decimal(item.payment_amount) + fine + penalty - paid)
        status = InstallmentStatus(item.status)
        due = parse_iso_date(getattr(item, "due_date", None))
        overdue = status == InstallmentStatus.OVERDUE or (
            remaining > 0 and due is not None and due < datetime.now(UTC).date()
        )
        return ScheduleItemOut(
            id=item.id,
            contract_id=item.contract_id,
            period_number=item.period_number,
            payment_amount=to_decimal(item.payment_amount),
            principal_amount=to_decimal(item.principal_amount),
            interest_amount=to_decimal(item.interest_amount),
            remaining_balance=to_decimal(item.remaining_balance),
            paid_amount=paid,
            status=status,
            due_date=getattr(item, "due_date", None),
            fine_amount=fine,
            penalty_amount=penalty,
            remaining_due=max(Decimal("0.00"), remaining),
            overdue=overdue,
            penalty_accrued_through=getattr(item, "penalty_accrued_through", None),
            overdue_since=getattr(item, "overdue_since", None),
        )
