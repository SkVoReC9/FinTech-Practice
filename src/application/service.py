import json
import random
import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from src.application.models import ApplicationModel, ApplicationStatus
from src.application.repo import ApplicationRepo
from src.application.schemas import ApplicationCreate, ApplicationOut
from src.client.service import ClientService
from src.contract.service import ContractService
from src.product.models import TermUnit
from src.product.service import ProductService
from src.shared.annuity import PeriodUnit, future_monthly_obligation
from src.shared.decimal_utils import money, rate, to_decimal
from src.shared.errors import ConflictError
from src.underwriting.service import UnderwritingService


class ApplicationService:
    def __init__(
        self,
        db: Session,
        repo: ApplicationRepo,
        client_service: ClientService,
        product_service: ProductService,
        underwriting_service: UnderwritingService,
        contract_service: ContractService,
    ):
        self.db = db
        self.repo = repo
        self.client_service = client_service
        self.product_service = product_service
        self.underwriting_service = underwriting_service
        self.contract_service = contract_service

    def create(self, payload: ApplicationCreate) -> ApplicationOut:
        self.client_service.get_entity(payload.client_id)
        product = self.product_service.get_entity(payload.product_id)
        self.product_service.validate_amount_and_term(product, payload.amount, payload.term)

        application = ApplicationModel(
            id=str(uuid.uuid4()),
            client_id=payload.client_id,
            product_id=payload.product_id,
            amount=str(money(payload.amount)),
            term=payload.term,
            status=ApplicationStatus.DRAFT.value,
        )
        return self._to_out(self.repo.save(application))

    def get(self, application_id: str) -> ApplicationOut:
        return self._to_out(self.repo.get_by_id(application_id))

    def submit(self, application_id: str) -> ApplicationOut:
        application = self.repo.get_by_id(application_id)
        if application.status != ApplicationStatus.DRAFT.value:
            raise ConflictError(
                f"Application status must be DRAFT, got {application.status}",
                code="invalid_application_status",
            )

        client = self.client_service.get_entity(application.client_id)
        product = self.product_service.get_entity(application.product_id)
        amount = to_decimal(application.amount)

        annual_rate = self._random_rate(
            to_decimal(product.min_annual_rate),
            to_decimal(product.max_annual_rate),
        )
        unit = (
            PeriodUnit.MONTH
            if product.term_unit == TermUnit.MONTH.value
            else PeriodUnit.DAY
        )
        future_monthly = future_monthly_obligation(
            amount,
            annual_rate,
            application.term,
            unit,
        )

        application.annual_rate = str(annual_rate)
        application.future_monthly = str(future_monthly)
        application.status = ApplicationStatus.SUBMITTED.value

        decision = self.underwriting_service.decide(
            product_type=product.product_type,
            client=client,
            future_monthly=future_monthly,
        )
        application.decision_reasons = json.dumps(decision.reasons, ensure_ascii=False)

        if decision.approved:
            application.status = ApplicationStatus.APPROVED.value
            self.repo.save(application)
            self.contract_service.create_from_application(application, product)
        else:
            application.status = ApplicationStatus.REJECTED.value
            self.repo.save(application)

        return self._to_out(self.repo.get_by_id(application_id))

    @staticmethod
    def _random_rate(min_rate: Decimal, max_rate: Decimal) -> Decimal:
        # Uniform in [min, max], quantized to 4 dp for reproducibility-friendly storage.
        span = float(max_rate - min_rate)
        value = float(min_rate) + random.random() * span
        return rate(value)

    @staticmethod
    def _to_out(application: ApplicationModel) -> ApplicationOut:
        reasons: list[str] = []
        if application.decision_reasons:
            reasons = json.loads(application.decision_reasons)
        return ApplicationOut(
            id=application.id,
            client_id=application.client_id,
            product_id=application.product_id,
            amount=to_decimal(application.amount),
            term=application.term,
            status=ApplicationStatus(application.status),
            annual_rate=rate(application.annual_rate) if application.annual_rate else None,
            future_monthly=(
                to_decimal(application.future_monthly) if application.future_monthly else None
            ),
            decision_reasons=reasons,
        )
