import uuid

from src.application.models import ApplicationModel
from src.contract.models import ContractModel, ContractStatus
from src.contract.repo import ContractRepo
from src.contract.schemas import ContractOut
from src.product.models import ProductModel, TermUnit
from src.schedule.service import ScheduleService
from src.shared.annuity import PeriodUnit
from src.shared.decimal_utils import rate, to_decimal
from src.shared.errors import ConflictError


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
        )
        return self._to_out(saved)

    def get(self, contract_id: str) -> ContractOut:
        return self._to_out(self.repo.get_by_id(contract_id))

    def get_entity(self, contract_id: str) -> ContractModel:
        return self.repo.get_by_id(contract_id)

    def mark_closed(self, contract_id: str) -> ContractOut:
        contract = self.repo.get_by_id(contract_id)
        contract.status = ContractStatus.CLOSED.value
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
        )
