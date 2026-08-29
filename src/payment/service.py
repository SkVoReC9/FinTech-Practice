import uuid
from decimal import Decimal

from src.contract.models import ContractStatus
from src.contract.service import ContractService
from src.payment.models import PaymentModel
from src.payment.repo import PaymentRepo
from src.payment.schemas import PaymentOut
from src.schedule.service import ScheduleService
from src.shared.decimal_utils import money, to_decimal
from src.shared.errors import ConflictError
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
