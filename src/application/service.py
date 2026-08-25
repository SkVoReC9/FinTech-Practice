import json
import os
import random
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from src.application.models import (
    ApplicationModel,
    ApplicationStatus,
    CarCondition,
    PropertyKind,
)
from src.application.repo import ApplicationRepo
from src.application.schemas import ApplicationCreate, ApplicationOut
from src.client.service import ClientService
from src.contract.service import ContractService
from src.product.models import ProductType, TermUnit
from src.product.service import ProductService
from src.shared.annuity import PeriodUnit, future_monthly_obligation
from src.shared.decimal_utils import money, rate, to_decimal
from src.shared.errors import ConflictError, ValidationAppError
from src.underwriting.service import UnderwritingService


def _documents_ttl_hours() -> int:
    raw = os.getenv("DOCUMENTS_TTL_HOURS", "72")
    try:
        return max(1, int(raw))
    except ValueError:
        return 72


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

        amount = money(payload.amount)
        car_condition: str | None = None
        insurance_osago: bool | None = None
        insurance_kasko: bool | None = None
        grace_period: bool | None = None
        property_amount: str | None = None
        down_payment: str | None = None
        property_kind: str | None = None

        if product.product_type == ProductType.AUTOCREDIT.value:
            if payload.car_condition is None:
                raise ValidationAppError(
                    "car_condition is required for AUTOCREDIT",
                    code="car_condition_required",
                )
            if payload.car_condition not in CarCondition:
                raise ValidationAppError(
                    "car_condition must be NEW, USED, or ANY",
                    code="invalid_car_condition",
                )
            if not payload.insurance_osago and not payload.insurance_kasko:
                raise ValidationAppError(
                    "At least one of insurance_osago or insurance_kasko must be true",
                    code="insurance_required",
                )
            car_condition = payload.car_condition.value
            insurance_osago = bool(payload.insurance_osago) if payload.insurance_osago is not None else False
            insurance_kasko = bool(payload.insurance_kasko) if payload.insurance_kasko is not None else False

        elif product.product_type == ProductType.CARD.value:
            if payload.grace_period is None:
                raise ValidationAppError(
                    "grace_period is required for CARD",
                    code="grace_period_required",
                )
            grace_period = bool(payload.grace_period)

        elif product.product_type == ProductType.IPOTEKA.value:
            if payload.property_amount is None or payload.down_payment is None:
                raise ValidationAppError(
                    "property_amount and down_payment are required for IPOTEKA",
                    code="property_fields_required",
                )
            if payload.property_kind is None:
                raise ValidationAppError(
                    "property_kind is required for IPOTEKA",
                    code="property_kind_required",
                )
            if payload.property_kind not in PropertyKind:
                raise ValidationAppError(
                    "property_kind must be SECONDARY or NEWBUILD",
                    code="invalid_property_kind",
                )
            prop_amt = money(payload.property_amount)
            down = money(payload.down_payment)
            if not (prop_amt > down > Decimal("0")):
                raise ValidationAppError(
                    "property_amount must be greater than down_payment, and down_payment must be positive",
                    code="invalid_property_amounts",
                )
            amount = money(prop_amt - down)
            property_amount = str(prop_amt)
            down_payment = str(down)
            property_kind = payload.property_kind.value

        self.product_service.validate_amount_and_term(product, amount, payload.term)

        application = ApplicationModel(
            id=str(uuid.uuid4()),
            client_id=payload.client_id,
            product_id=payload.product_id,
            amount=str(amount),
            term=payload.term,
            status=ApplicationStatus.DRAFT.value,
            documents_provided=False,
            car_condition=car_condition,
            insurance_osago=insurance_osago,
            insurance_kasko=insurance_kasko,
            grace_period=grace_period,
            property_amount=property_amount,
            down_payment=down_payment,
            property_kind=property_kind,
        )
        return self._to_out(self.repo.save(application))

    def get(self, application_id: str) -> ApplicationOut:
        application = self.repo.get_by_id(application_id)
        application = self._expire_documents_if_needed(application)
        return self._to_out(application)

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

        if not decision.approved:
            application.status = ApplicationStatus.REJECTED.value
            self.repo.save(application)
            return self._to_out(self.repo.get_by_id(application_id))

        if product.product_type == ProductType.IPOTEKA.value:
            due = datetime.now(UTC) + timedelta(hours=_documents_ttl_hours())
            application.status = ApplicationStatus.PENDING_DOCUMENTS.value
            application.documents_due_at = due.isoformat()
            application.documents_provided = False
            self.repo.save(application)
            return self._to_out(self.repo.get_by_id(application_id))

        application.status = ApplicationStatus.APPROVED.value
        self.repo.save(application)
        self.contract_service.create_from_application(application, product)
        return self._to_out(self.repo.get_by_id(application_id))

    def confirm_documents(self, application_id: str) -> ApplicationOut:
        application = self._expire_documents_if_needed(self.repo.get_by_id(application_id))
        if application.status != ApplicationStatus.PENDING_DOCUMENTS.value:
            raise ConflictError(
                f"Application status must be PENDING_DOCUMENTS, got {application.status}",
                code="invalid_application_status",
            )

        product = self.product_service.get_entity(application.product_id)
        application.documents_provided = True
        application.status = ApplicationStatus.APPROVED.value
        self.repo.save(application)
        self.contract_service.create_from_application(application, product)
        return self._to_out(self.repo.get_by_id(application_id))

    def decline_documents(self, application_id: str) -> ApplicationOut:
        application = self._expire_documents_if_needed(self.repo.get_by_id(application_id))
        if application.status != ApplicationStatus.PENDING_DOCUMENTS.value:
            raise ConflictError(
                f"Application status must be PENDING_DOCUMENTS, got {application.status}",
                code="invalid_application_status",
            )

        reasons = self._load_reasons(application)
        if "documents_declined" not in reasons:
            reasons.append("documents_declined")
        application.decision_reasons = json.dumps(reasons, ensure_ascii=False)
        application.status = ApplicationStatus.REJECTED.value
        self.repo.save(application)
        return self._to_out(self.repo.get_by_id(application_id))

    def _expire_documents_if_needed(self, application: ApplicationModel) -> ApplicationModel:
        if application.status != ApplicationStatus.PENDING_DOCUMENTS.value:
            return application
        if not application.documents_due_at:
            return application

        due = datetime.fromisoformat(application.documents_due_at)
        if due.tzinfo is None:
            due = due.replace(tzinfo=UTC)
        if datetime.now(UTC) <= due:
            return application

        reasons = self._load_reasons(application)
        if "documents_ttl_expired" not in reasons:
            reasons.append("documents_ttl_expired")
        application.decision_reasons = json.dumps(reasons, ensure_ascii=False)
        application.status = ApplicationStatus.REJECTED.value
        return self.repo.save(application)

    @staticmethod
    def _load_reasons(application: ApplicationModel) -> list[str]:
        if not application.decision_reasons:
            return []
        return list(json.loads(application.decision_reasons))

    @staticmethod
    def _random_rate(min_rate: Decimal, max_rate: Decimal) -> Decimal:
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
            documents_due_at=application.documents_due_at,
            documents_provided=bool(application.documents_provided),
            car_condition=(
                CarCondition(application.car_condition) if application.car_condition else None
            ),
            insurance_osago=application.insurance_osago,
            insurance_kasko=application.insurance_kasko,
            grace_period=application.grace_period,
            property_amount=(
                to_decimal(application.property_amount) if application.property_amount else None
            ),
            down_payment=(
                to_decimal(application.down_payment) if application.down_payment else None
            ),
            property_kind=(
                PropertyKind(application.property_kind) if application.property_kind else None
            ),
        )
