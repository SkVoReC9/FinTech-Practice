import uuid
from datetime import UTC, datetime
from decimal import Decimal

from src.application.models import ApplicationModel
from src.contract.models import ContractModel, ContractStatus
from src.contract.repo import ContractRepo
from src.contract.schemas import ContractOut
from src.product.models import ProductModel, TermUnit
from src.schedule.service import ScheduleService
from src.shared.annuity import PeriodUnit
from src.shared.decimal_utils import money, rate, to_decimal
from src.shared.errors import ConflictError
from src.shared.logging_setup import get_logger

logger = get_logger("contract")


class ContractService:
    def __init__(self, repo: ContractRepo, schedule_service: ScheduleService):
        self.repo = repo
        self.schedule_service = schedule_service

    def create_from_application(
        self,
        application: ApplicationModel,
        product: ProductModel,
    ) -> ContractOut:
        existing = self.repo.get_by_application_id(application.id)
        if existing is not None:
            raise ConflictError(
                "Contract already exists for application",
                code="contract_exists",
            )
        if application.annual_rate is None:
            raise ConflictError("Application has no annual_rate", code="missing_rate")

        created_at = datetime.now(UTC).isoformat()
        start = datetime.now(UTC).date()
        contract = ContractModel(
            id=str(uuid.uuid4()),
            application_id=application.id,
            client_id=application.client_id,
            product_id=application.product_id,
            amount=application.amount,
            term=application.term,
            term_unit=product.term_unit,
            annual_rate=application.annual_rate,
            status=ContractStatus.ACTIVE.value,
            created_at=created_at,
            remaining_principal=application.amount,
            unpaid_interest="0.00",
            last_payment_at=start.isoformat(),
        )
        saved = self.repo.save(contract)

        unit = (
            PeriodUnit.MONTH
            if product.term_unit == TermUnit.MONTH.value
            else PeriodUnit.DAY
        )
        self.schedule_service.create_for_contract(
            contract_id=saved.id,
            principal=to_decimal(saved.amount),
            annual_rate=to_decimal(saved.annual_rate),
            periods=saved.term,
            unit=unit,
            start_date=start,
        )
        logger.info(
            "contract_created contract_id=%s application_id=%s client_id=%s amount=%s",
            saved.id,
            saved.application_id,
            saved.client_id,
            saved.amount,
        )
        return self._to_out(saved)

    def get(self, contract_id: str) -> ContractOut:
        return self._to_out(self.repo.get_by_id(contract_id))

    def get_entity(self, contract_id: str) -> ContractModel:
        return self.repo.get_by_id(contract_id)

    def mark_closed(self, contract_id: str) -> ContractOut:
        contract = self.repo.get_by_id(contract_id)
        contract.status = ContractStatus.CLOSED.value
        contract.remaining_principal = "0.00"
        contract.unpaid_interest = "0.00"
        saved = self.repo.save(contract)
        logger.info("contract_closed contract_id=%s", saved.id)
        return self._to_out(saved)

    def save_balances(
        self,
        contract_id: str,
        *,
        remaining_principal: Decimal,
        unpaid_interest: Decimal,
        last_payment_at: str,
    ) -> ContractOut:
        contract = self.repo.get_by_id(contract_id)
        contract.remaining_principal = str(money(remaining_principal))
        contract.unpaid_interest = str(money(unpaid_interest))
        contract.last_payment_at = last_payment_at
        return self._to_out(self.repo.save(contract))

    @staticmethod
    def _to_out(contract: ContractModel) -> ContractOut:
        return ContractOut(
            id=contract.id,
            application_id=contract.application_id,
            client_id=contract.client_id,
            product_id=contract.product_id,
            amount=to_decimal(contract.amount),
            term=contract.term,
            term_unit=contract.term_unit,
            annual_rate=rate(contract.annual_rate),
            status=ContractStatus(contract.status),
            remaining_principal=to_decimal(
                getattr(contract, "remaining_principal", None) or contract.amount
            ),
            unpaid_interest=to_decimal(
                getattr(contract, "unpaid_interest", None) or "0"
            ),
            last_payment_at=getattr(contract, "last_payment_at", None),
        )
