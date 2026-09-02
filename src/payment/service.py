import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

from src.contract.models import ContractStatus
from src.contract.service import ContractService
from src.payment.models import PaymentModel
from src.payment.repo import PaymentRepo
from src.payment.schemas import (
    EarlyRepaymentOut,
    EarlyRepaymentQuoteOut,
    PaymentOut,
)
from src.schedule.service import ScheduleService, parse_iso_date
from src.shared.annuity import PeriodUnit, period_rate
from src.shared.decimal_utils import money, to_decimal
from src.shared.errors import ConflictError, ValidationAppError
from src.shared.logging_setup import get_logger

logger = get_logger("payment")


class PaymentService:
    def __init__(
        self,
        repo: PaymentRepo,
        schedule_service: ScheduleService,
        contract_service: ContractService,
    ):
        self.repo = repo
        self.schedule_service = schedule_service
        self.contract_service = contract_service

    def pay(self, contract_id: str, amount: Decimal) -> PaymentOut:
        contract = self.contract_service.get_entity(contract_id)
        if contract.status != ContractStatus.ACTIVE.value:
            raise ConflictError(
                f"Contract must be ACTIVE, got {contract.status}",
                code="contract_not_active",
            )

        item = self.schedule_service.apply_payment(contract_id, amount)
        # Reduce tracked principal by share of this installment payment
        self._sync_principal_after_installment(contract_id, item, amount)

        payment = self.repo.save(
            PaymentModel(
                id=str(uuid.uuid4()),
                contract_id=contract_id,
                schedule_item_id=item.id,
                amount=str(money(amount)),
            )
        )

        contract_status = contract.status
        if self.schedule_service.all_paid(contract_id):
            closed = self.contract_service.mark_closed(contract_id)
            contract_status = closed.status.value

        logger.info(
            "payment_created payment_id=%s contract_id=%s amount=%s "
            "contract_status=%s installment_status=%s",
            payment.id,
            payment.contract_id,
            payment.amount,
            contract_status,
            item.status,
        )
        return PaymentOut(
            id=payment.id,
            contract_id=payment.contract_id,
            schedule_item_id=payment.schedule_item_id,
            amount=to_decimal(payment.amount),
            contract_status=contract_status,
            installment_status=item.status,
        )

    def early_repayment_quote(
        self, contract_id: str, *, as_of: date | None = None
    ) -> EarlyRepaymentQuoteOut:
        contract = self.contract_service.get_entity(contract_id)
        if contract.status != ContractStatus.ACTIVE.value:
            raise ConflictError(
                f"Contract must be ACTIVE, got {contract.status}",
                code="contract_not_active",
            )
        today = as_of or datetime.now(UTC).date()
        principal, unpaid = self._compute_accrued(contract, today)
        return EarlyRepaymentQuoteOut(
            remaining_principal=principal,
            unpaid_interest=unpaid,
            max_amount=money(principal + unpaid),
            last_payment_at=contract.last_payment_at,
            as_of=today,
        )

    def early_repay(
        self,
        contract_id: str,
        amount: Decimal,
        *,
        as_of: date | None = None,
    ) -> EarlyRepaymentOut:
        contract = self.contract_service.get_entity(contract_id)
        if contract.status != ContractStatus.ACTIVE.value:
            raise ConflictError(
                f"Contract must be ACTIVE, got {contract.status}",
                code="contract_not_active",
            )

        today = as_of or datetime.now(UTC).date()
        amount = money(amount)
        if amount <= 0:
            raise ValidationAppError("Payment amount must be positive", code="invalid_payment_amount")

        principal, unpaid = self._compute_accrued(contract, today)
        max_amount = money(principal + unpaid)
        if amount > max_amount:
            raise ValidationAppError(
                f"Payment exceeds max early repayment {max_amount}",
                code="payment_exceeds_early_max",
            )

        interest_paid = money(min(amount, unpaid))
        principal_paid = money(amount - interest_paid)
        unpaid_left = money(unpaid - interest_paid)
        principal_left = money(principal - principal_paid)

        unit = (
            PeriodUnit.MONTH
            if contract.term_unit == "MONTH"
            else PeriodUnit.DAY
        )
        open_items = [
            i
            for i in self.schedule_service.repo.list_by_contract(contract_id)
            if i.status != "PAID"
        ]
        remaining_periods = len(open_items) if unit == PeriodUnit.MONTH else 1
        due = parse_iso_date(open_items[0].due_date) if open_items else today

        if principal_left <= 0 and unpaid_left <= 0:
            item = self.schedule_service.mark_open_paid(contract_id)
            if item is None:
                raise ConflictError("No open installments to pay", code="no_open_installments")
            payment = self.repo.save(
                PaymentModel(
                    id=str(uuid.uuid4()),
                    contract_id=contract_id,
                    schedule_item_id=item.id,
                    amount=str(amount),
                )
            )
            closed = self.contract_service.mark_closed(contract_id)
            out = PaymentOut(
                id=payment.id,
                contract_id=payment.contract_id,
                schedule_item_id=payment.schedule_item_id,
                amount=amount,
                contract_status=closed.status.value,
                installment_status=item.status,
            )
            principal_left = Decimal("0.00")
            unpaid_left = Decimal("0.00")
        else:
            self.contract_service.save_balances(
                contract_id,
                remaining_principal=principal_left,
                unpaid_interest=unpaid_left,
                last_payment_at=today.isoformat(),
            )
            item = self.schedule_service.rebuild_open_schedule(
                contract_id=contract_id,
                remaining_principal=principal_left,
                unpaid_interest=unpaid_left,
                annual_rate=to_decimal(contract.annual_rate),
                unit=unit,
                remaining_periods=remaining_periods,
                due_date=due,
                as_of=today,
            )
            if item is None:
                raise ConflictError("Failed to rebuild schedule", code="schedule_rebuild_failed")
            payment = self.repo.save(
                PaymentModel(
                    id=str(uuid.uuid4()),
                    contract_id=contract_id,
                    schedule_item_id=item.id,
                    amount=str(amount),
                )
            )
            out = PaymentOut(
                id=payment.id,
                contract_id=payment.contract_id,
                schedule_item_id=payment.schedule_item_id,
                amount=amount,
                contract_status=contract.status,
                installment_status=item.status,
            )

        logger.info(
            "early_repayment contract_id=%s amount=%s interest_paid=%s principal_paid=%s",
            contract_id,
            amount,
            interest_paid,
            principal_paid,
        )
        return EarlyRepaymentOut(
            payment=out,
            remaining_principal=principal_left,
            unpaid_interest=unpaid_left,
            interest_paid=interest_paid,
            principal_paid=principal_paid,
        )

    @staticmethod
    def _compute_accrued(contract, as_of: date) -> tuple[Decimal, Decimal]:
        principal = to_decimal(
            getattr(contract, "remaining_principal", None) or contract.amount
        )
        unpaid = to_decimal(getattr(contract, "unpaid_interest", None) or "0")
        last = parse_iso_date(getattr(contract, "last_payment_at", None))
        if last is None:
            last = parse_iso_date(getattr(contract, "created_at", None)) or as_of
        days = max(0, (as_of - last).days)
        if days > 0 and principal > 0:
            daily = period_rate(to_decimal(contract.annual_rate), PeriodUnit.DAY)
            unpaid = money(unpaid + principal * daily * Decimal(days))
        return principal, unpaid

    def _sync_principal_after_installment(
        self, contract_id: str, item, amount: Decimal
    ) -> None:
        """Allocate installment payment: interest of the row first, then principal."""
        contract = self.contract_service.get_entity(contract_id)
        principal = to_decimal(
            getattr(contract, "remaining_principal", None) or contract.amount
        )
        unpaid = to_decimal(getattr(contract, "unpaid_interest", None) or "0")
        today = datetime.now(UTC).date()
        prev_paid = money(to_decimal(item.paid_amount) - amount)
        interest_before = money(
            max(Decimal("0.00"), to_decimal(item.interest_amount) - prev_paid)
        )
        interest_paid = money(min(amount, interest_before))
        principal_paid = money(amount - interest_paid)
        unpaid = money(max(Decimal("0.00"), unpaid - interest_paid))
        principal = money(max(Decimal("0.00"), principal - principal_paid))
        self.contract_service.save_balances(
            contract_id,
            remaining_principal=principal,
            unpaid_interest=unpaid,
            last_payment_at=today.isoformat(),
        )
