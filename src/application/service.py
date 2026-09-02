import json
import os
import random
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from sqlalchemy.orm import Session

from src.application.conveyor import now_iso, stage_due_iso
from src.application.models import (
    ApplicationClarificationFileModel,
    ApplicationModel,
    ApplicationStatus,
    CarCondition,
    ClarificationType,
    PropertyKind,
)
from src.application.repo import ApplicationRepo
from src.application.schemas import (
    ApplicationCreate,
    ApplicationOut,
    ClarificationFileOut,
    ObligationsClarificationIn,
    OfferSnapshotOut,
    StatusEventOut,
)
from src.client.service import ClientService
from src.contract.service import ContractService
from src.product.models import ProductType, TermUnit
from src.product.service import ProductService
from src.shared.annuity import PeriodUnit, future_monthly_obligation
from src.shared.decimal_utils import money, rate, to_decimal
from src.shared.errors import ConflictError, ValidationAppError
from src.shared.logging_setup import get_logger
from src.underwriting.rules import (
    CLARIFICATION_MESSAGES,
    DecisionReason,
    Verdict,
    decision_reason_ru,
)
from src.underwriting.service import UnderwritingService
from src.user.repo import UserRepo
from src.user.service import UserService

logger = get_logger("application")

WORK_PROOF_EXTS = {".pdf", ".jpg", ".jpeg", ".doc", ".docx"}
NDFL_EXTS = {".pdf", ".doc", ".docx"}
COLLATERAL_EXTS = {".pdf", ".jpg", ".jpeg", ".doc", ".docx"}

MIME_BY_EXT = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def _documents_ttl_hours() -> int:
    raw = os.getenv("DOCUMENTS_TTL_HOURS", "72")
    try:
        return max(1, int(raw))
    except ValueError:
        return 72


def _uploads_root() -> Path:
    root = Path(os.getenv("UPLOADS_DIR", "uploads"))
    return root / "clarifications"


class ApplicationService:
    def __init__(
        self,
        db: Session,
        repo: ApplicationRepo,
        client_service: ClientService,
        product_service: ProductService,
        underwriting_service: UnderwritingService,
        contract_service: ContractService,
        user_repo: UserRepo | None = None,
        user_service: UserService | None = None,
    ):
        self.db = db
        self.repo = repo
        self.client_service = client_service
        self.product_service = product_service
        self.underwriting_service = underwriting_service
        self.contract_service = contract_service
        self.user_repo = user_repo or UserRepo(db)
        self.user_service = user_service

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
        self._validate_offer_snapshot(payload.offer_snapshot, amount, payload.term)

        created_at = now_iso()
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
            clarification_satisfied=False,
            created_at=created_at,
            offer_snapshot=payload.offer_snapshot.model_dump_json(),
        )
        saved = self.repo.save(application)
        self._transition(saved, None, ApplicationStatus.DRAFT.value, note="created")
        self.db.commit()
        logger.info(
            "application_created application_id=%s client_id=%s product_id=%s "
            "amount=%s term=%s status=%s",
            saved.id,
            saved.client_id,
            saved.product_id,
            saved.amount,
            saved.term,
            saved.status,
        )
        return self._to_out(self.repo.get_by_id(saved.id))

    def get(self, application_id: str) -> ApplicationOut:
        application = self.repo.get_by_id(application_id)
        application = self._expire_documents_if_needed(application)
        return self._to_out(application)

    def list_for_user(self, user_id: str) -> list[ApplicationOut]:
        user = self.user_repo.get_by_id(user_id)
        rows = self.repo.list_by_client_id(user.client_id)
        result: list[ApplicationOut] = []
        for row in rows:
            expired = self._expire_documents_if_needed(row)
            result.append(self._to_out(expired))
        return result

    def list_for_client(self, client_id: str) -> list[ApplicationOut]:
        self.client_service.get_entity(client_id)
        rows = self.repo.list_by_client_id(client_id)
        return [self._to_out(self._expire_documents_if_needed(row)) for row in rows]

    def submit(self, application_id: str) -> ApplicationOut:
        application = self.repo.get_by_id(application_id)
        if application.status != ApplicationStatus.DRAFT.value:
            raise ConflictError(
                f"Application status must be DRAFT, got {application.status}",
                code="invalid_application_status",
            )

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
        application.stage_due_at = stage_due_iso()
        self._transition(
            application,
            ApplicationStatus.DRAFT.value,
            ApplicationStatus.SUBMITTED.value,
            note="submitted_to_conveyor",
        )
        self.repo.save(application)
        logger.info(
            "application_submitted application_id=%s status=SUBMITTED stage_due_at=%s",
            application_id,
            application.stage_due_at,
        )
        return self._to_out(self.repo.get_by_id(application_id))

    def advance_one(self, application_id: str) -> ApplicationOut:
        application = self.repo.get_by_id(application_id)
        self._advance_application(application)
        return self._to_out(self.repo.get_by_id(application_id))

    def advance_due_batch(self) -> int:
        due = self.repo.list_due_for_conveyor(now_iso=now_iso())
        count = 0
        for application in due:
            try:
                self._advance_application(application)
                count += 1
            except Exception:
                logger.exception(
                    "conveyor_advance_failed application_id=%s",
                    application.id,
                )
        return count

    def drain_until_wait(self, application_id: str, *, max_steps: int = 20) -> ApplicationOut:
        """Test helper: advance until terminal / clarification / pending docs."""
        waiting = {
            ApplicationStatus.CLARIFICATION.value,
            ApplicationStatus.PENDING_DOCUMENTS.value,
            ApplicationStatus.APPROVED.value,
            ApplicationStatus.DEPOSIT_LOAN.value,
            ApplicationStatus.REJECTED.value,
            ApplicationStatus.REJECTED_BY_USER.value,
            ApplicationStatus.DRAFT.value,
        }
        for _ in range(max_steps):
            application = self.repo.get_by_id(application_id)
            if application.status in waiting:
                break
            if application.stage_due_at:
                application.stage_due_at = now_iso()
                self.repo.save(application)
            self._advance_application(self.repo.get_by_id(application_id))
        return self._to_out(self.repo.get_by_id(application_id))

    def submit_clarification_obligations(
        self,
        application_id: str,
        payload: ObligationsClarificationIn,
    ) -> ApplicationOut:
        application = self.repo.get_by_id(application_id)
        self._require_clarification(application, ClarificationType.OBLIGATIONS)
        application.clarification_monthly_payments = str(money(payload.monthly_payments))
        application.clarification_obligations_count = payload.obligations_count
        application.clarification_satisfied = True
        application.stage_due_at = stage_due_iso()
        self._transition(
            application,
            ApplicationStatus.CLARIFICATION.value,
            ApplicationStatus.SCORING.value,
            note="obligations_clarification_received",
        )
        self.repo.save(application)
        logger.info(
            "clarification_obligations application_id=%s payments=%s count=%s",
            application_id,
            application.clarification_monthly_payments,
            application.clarification_obligations_count,
        )
        return self._to_out(self.repo.get_by_id(application_id))

    def submit_clarification_files(
        self,
        application_id: str,
        *,
        files: list[tuple[str, str, bytes, str | None]],
    ) -> ApplicationOut:
        """files: list of (role, original_name, content, content_type)."""
        application = self.repo.get_by_id(application_id)
        if application.status != ApplicationStatus.CLARIFICATION.value:
            raise ConflictError(
                f"Application status must be CLARIFICATION, got {application.status}",
                code="invalid_application_status",
            )
        ctype = application.clarification_type
        if ctype not in (
            ClarificationType.WORK_PROOF.value,
            ClarificationType.NDFL_2.value,
            ClarificationType.COLLATERAL_EGRN.value,
        ):
            raise ConflictError(
                f"Clarification type {ctype} does not accept files",
                code="invalid_clarification_type",
            )

        if ctype == ClarificationType.WORK_PROOF.value:
            self._validate_and_store_files(
                application,
                files,
                allowed_roles={"work_proof"},
                allowed_exts=WORK_PROOF_EXTS,
                min_count=1,
            )
        elif ctype == ClarificationType.NDFL_2.value:
            self._validate_and_store_files(
                application,
                files,
                allowed_roles={"ndfl"},
                allowed_exts=NDFL_EXTS,
                min_count=1,
            )
        else:
            roles = {role for role, *_ in files}
            if roles != {"collateral", "egrn"}:
                raise ValidationAppError(
                    "COLLATERAL_EGRN requires files with roles collateral and egrn",
                    code="clarification_files_required",
                )
            self._validate_and_store_files(
                application,
                files,
                allowed_roles={"collateral", "egrn"},
                allowed_exts=COLLATERAL_EXTS,
                min_count=2,
            )

        application.clarification_satisfied = True
        application.stage_due_at = stage_due_iso()
        self._transition(
            application,
            ApplicationStatus.CLARIFICATION.value,
            ApplicationStatus.SCORING.value,
            note=f"clarification_files_received:{ctype}",
        )
        self.repo.save(application)
        logger.info(
            "clarification_files application_id=%s type=%s count=%s",
            application_id,
            ctype,
            len(files),
        )
        return self._to_out(self.repo.get_by_id(application_id))

    def confirm_documents(self, application_id: str) -> ApplicationOut:
        application = self._expire_documents_if_needed(self.repo.get_by_id(application_id))
        if application.status != ApplicationStatus.PENDING_DOCUMENTS.value:
            raise ConflictError(
                f"Application status must be PENDING_DOCUMENTS, got {application.status}",
                code="invalid_application_status",
            )

        application.documents_provided = True
        self._transition(
            application,
            ApplicationStatus.PENDING_DOCUMENTS.value,
            ApplicationStatus.APPROVED.value,
            note="documents_confirmed",
        )
        application.stage_due_at = None
        self.repo.save(application)
        logger.info(
            "documents_confirmed application_id=%s status=APPROVED",
            application_id,
        )
        return self._to_out(self.repo.get_by_id(application_id))

    def disburse(self, application_id: str) -> ApplicationOut:
        """User accepts funds: APPROVED → DEPOSIT_LOAN, contract + loan balance."""
        application = self.repo.get_by_id(application_id)
        if application.status != ApplicationStatus.APPROVED.value:
            raise ConflictError(
                f"Application status must be APPROVED, got {application.status}",
                code="invalid_application_status",
            )
        product = self.product_service.get_entity(application.product_id)
        self._transition(
            application,
            ApplicationStatus.APPROVED.value,
            ApplicationStatus.DEPOSIT_LOAN.value,
            note="user_disburse",
        )
        application.stage_due_at = None
        self.repo.save(application)
        self.contract_service.create_from_application(application, product)
        self._apply_approved_obligation(application)
        self._credit_loan_balance(application)
        logger.info(
            "application_disbursed application_id=%s status=DEPOSIT_LOAN amount=%s",
            application_id,
            application.amount,
        )
        return self._to_out(self.repo.get_by_id(application_id))

    def refuse_by_user(self, application_id: str) -> ApplicationOut:
        application = self.repo.get_by_id(application_id)
        if application.status != ApplicationStatus.APPROVED.value:
            raise ConflictError(
                f"Application status must be APPROVED, got {application.status}",
                code="invalid_application_status",
            )
        reasons = self._load_reasons(application)
        if DecisionReason.REJECTED_BY_USER.value not in reasons:
            reasons.append(DecisionReason.REJECTED_BY_USER.value)
        application.decision_reasons = json.dumps(reasons, ensure_ascii=False)
        self._transition(
            application,
            ApplicationStatus.APPROVED.value,
            ApplicationStatus.REJECTED_BY_USER.value,
            note="user_refuse",
        )
        application.stage_due_at = None
        self.repo.save(application)
        logger.info(
            "application_refused_by_user application_id=%s status=REJECTED_BY_USER",
            application_id,
        )
        return self._to_out(self.repo.get_by_id(application_id))

    def decline_documents(self, application_id: str) -> ApplicationOut:
        application = self._expire_documents_if_needed(self.repo.get_by_id(application_id))
        if application.status != ApplicationStatus.PENDING_DOCUMENTS.value:
            raise ConflictError(
                f"Application status must be PENDING_DOCUMENTS, got {application.status}",
                code="invalid_application_status",
            )

        reasons = self._load_reasons(application)
        if DecisionReason.DOCUMENTS_DECLINED.value not in reasons:
            reasons.append(DecisionReason.DOCUMENTS_DECLINED.value)
        application.decision_reasons = json.dumps(reasons, ensure_ascii=False)
        self._transition(
            application,
            ApplicationStatus.PENDING_DOCUMENTS.value,
            ApplicationStatus.REJECTED.value,
            note="documents_declined",
        )
        application.stage_due_at = None
        self.repo.save(application)
        logger.warning(
            "documents_declined application_id=%s status=REJECTED",
            application_id,
        )
        return self._to_out(self.repo.get_by_id(application_id))

    def _advance_application(self, application: ApplicationModel) -> None:
        status = application.status
        if status == ApplicationStatus.SUBMITTED.value:
            self._transition(
                application,
                status,
                ApplicationStatus.IN_CHECK.value,
                note="conveyor_in_check",
            )
            application.stage_due_at = stage_due_iso()
            self.repo.save(application)
            return

        if status == ApplicationStatus.IN_CHECK.value:
            self._transition(
                application,
                status,
                ApplicationStatus.SCORING.value,
                note="conveyor_scoring",
            )
            application.stage_due_at = stage_due_iso()
            self.repo.save(application)
            return

        if status == ApplicationStatus.SCORING.value:
            self._run_scoring(application)
            return

        # Not a conveyor-active status
        return

    def _run_scoring(self, application: ApplicationModel) -> None:
        client = self.client_service.get_entity(application.client_id)
        product = self.product_service.get_entity(application.product_id)
        future_monthly = to_decimal(application.future_monthly or "0")
        skip_edge = bool(application.clarification_satisfied)

        decision = self.underwriting_service.decide(
            product_type=product.product_type,
            client=client,
            future_monthly=future_monthly,
            skip_edge=skip_edge,
        )
        application.decision_reasons = json.dumps(
            decision.reasons or decision.edge_signals,
            ensure_ascii=False,
        )

        if decision.verdict == Verdict.FAIL:
            application.stage_due_at = None
            self._transition(
                application,
                ApplicationStatus.SCORING.value,
                ApplicationStatus.REJECTED.value,
                note="scoring_fail",
            )
            self.repo.save(application)
            logger.warning(
                "scoring_rejected application_id=%s reasons=%s",
                application.id,
                decision.reasons,
            )
            return

        if decision.verdict == Verdict.EDGE and decision.clarification_type is not None:
            ctype = decision.clarification_type
            application.clarification_type = ctype.value
            application.clarification_message = CLARIFICATION_MESSAGES[ctype]
            application.clarification_satisfied = False
            application.stage_due_at = None
            self._transition(
                application,
                ApplicationStatus.SCORING.value,
                ApplicationStatus.CLARIFICATION.value,
                note=f"edge:{ctype.value}",
            )
            self.repo.save(application)
            logger.info(
                "scoring_clarification application_id=%s type=%s",
                application.id,
                ctype.value,
            )
            return

        # PASS
        if product.product_type == ProductType.IPOTEKA.value:
            due = datetime.now(UTC) + timedelta(hours=_documents_ttl_hours())
            application.documents_due_at = due.isoformat()
            application.documents_provided = False
            application.stage_due_at = None
            self._transition(
                application,
                ApplicationStatus.SCORING.value,
                ApplicationStatus.PENDING_DOCUMENTS.value,
                note="scoring_pass_ipoteka",
            )
            self.repo.save(application)
            logger.info(
                "scoring_pending_documents application_id=%s",
                application.id,
            )
            return

        application.stage_due_at = None
        self._transition(
            application,
            ApplicationStatus.SCORING.value,
            ApplicationStatus.APPROVED.value,
            note="scoring_pass",
        )
        self.repo.save(application)
        logger.info("scoring_approved application_id=%s", application.id)

    def _require_clarification(
        self,
        application: ApplicationModel,
        expected: ClarificationType,
    ) -> None:
        if application.status != ApplicationStatus.CLARIFICATION.value:
            raise ConflictError(
                f"Application status must be CLARIFICATION, got {application.status}",
                code="invalid_application_status",
            )
        if application.clarification_type != expected.value:
            raise ConflictError(
                f"Expected clarification type {expected.value}, got {application.clarification_type}",
                code="invalid_clarification_type",
            )

    def _validate_and_store_files(
        self,
        application: ApplicationModel,
        files: list[tuple[str, str, bytes, str | None]],
        *,
        allowed_roles: set[str],
        allowed_exts: set[str],
        min_count: int,
    ) -> None:
        if len(files) < min_count:
            raise ValidationAppError(
                f"At least {min_count} file(s) required",
                code="clarification_files_required",
            )
        dest_dir = _uploads_root() / application.id
        dest_dir.mkdir(parents=True, exist_ok=True)
        uploaded_at = now_iso()

        for role, original_name, content, content_type in files:
            if role not in allowed_roles:
                raise ValidationAppError(
                    f"Unexpected file role {role}",
                    code="invalid_file_role",
                )
            ext = Path(original_name).suffix.lower()
            if ext not in allowed_exts:
                raise ValidationAppError(
                    f"File type {ext or '(none)'} not allowed for this clarification",
                    code="invalid_file_type",
                )
            if not content:
                raise ValidationAppError("Empty file not allowed", code="empty_file")

            file_id = str(uuid.uuid4())
            stored_name = f"{role}_{file_id}{ext}"
            stored_path = dest_dir / stored_name
            stored_path.write_bytes(content)

            row = ApplicationClarificationFileModel(
                id=file_id,
                application_id=application.id,
                role=role,
                original_name=original_name,
                stored_path=str(stored_path),
                content_type=content_type or MIME_BY_EXT.get(ext),
                uploaded_at=uploaded_at,
            )
            self.repo.add_clarification_file(row)

    def _transition(
        self,
        application: ApplicationModel,
        from_status: str | None,
        to_status: str,
        *,
        note: str | None = None,
    ) -> None:
        application.status = to_status
        self.repo.add_status_event(
            event_id=str(uuid.uuid4()),
            application_id=application.id,
            from_status=from_status,
            to_status=to_status,
            note=note,
        )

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
        if DecisionReason.DOCUMENTS_TTL_EXPIRED.value not in reasons:
            reasons.append(DecisionReason.DOCUMENTS_TTL_EXPIRED.value)
        application.decision_reasons = json.dumps(reasons, ensure_ascii=False)
        self._transition(
            application,
            ApplicationStatus.PENDING_DOCUMENTS.value,
            ApplicationStatus.REJECTED.value,
            note="documents_ttl_expired",
        )
        application.stage_due_at = None
        saved = self.repo.save(application)
        logger.warning(
            "documents_ttl_expired application_id=%s status=REJECTED",
            saved.id,
        )
        return saved

    @staticmethod
    def _load_reasons(application: ApplicationModel) -> list[str]:
        if not application.decision_reasons:
            return []
        return list(json.loads(application.decision_reasons))

    @staticmethod
    def _validate_offer_snapshot(snapshot, amount: Decimal, term: int) -> None:
        if money(snapshot.amount_from) > amount or amount > money(snapshot.amount_to):
            raise ValidationAppError(
                "Application amount is outside selected offer limits",
                code="amount_outside_offer",
            )
        if term < snapshot.term_from or term > snapshot.term_to:
            raise ValidationAppError(
                "Application term is outside selected offer limits",
                code="term_outside_offer",
            )
        if money(snapshot.rate_from) > money(snapshot.rate_to):
            raise ValidationAppError(
                "offer rate_from must be <= rate_to",
                code="invalid_offer_rates",
            )
        if money(snapshot.amount_from) > money(snapshot.amount_to):
            raise ValidationAppError(
                "offer amount_from must be <= amount_to",
                code="invalid_offer_amounts",
            )
        if snapshot.term_from > snapshot.term_to:
            raise ValidationAppError(
                "offer term_from must be <= term_to",
                code="invalid_offer_terms",
            )

    def _apply_approved_obligation(self, application: ApplicationModel) -> None:
        if not application.future_monthly:
            return
        self.client_service.add_current_load(
            application.client_id,
            to_decimal(application.future_monthly),
        )

    def _credit_loan_balance(self, application: ApplicationModel) -> None:
        user = self.user_repo.find_by_client_id(application.client_id)
        if user is None:
            logger.warning(
                "disburse_no_user application_id=%s client_id=%s",
                application.id,
                application.client_id,
            )
            return
        if self.user_service is None:
            from src.client.repo import ClientRepo
            from src.client.service import ClientService

            self.user_service = UserService(
                self.user_repo,
                ClientService(ClientRepo(self.db)),
            )
        self.user_service.credit_loan_balance(user.id, to_decimal(application.amount))

    @staticmethod
    def _random_rate(min_rate: Decimal, max_rate: Decimal) -> Decimal:
        span = float(max_rate - min_rate)
        value = float(min_rate) + random.random() * span
        return rate(value)

    def _to_out(self, application: ApplicationModel) -> ApplicationOut:
        reasons: list[str] = []
        if application.decision_reasons:
            reasons = json.loads(application.decision_reasons)

        events = [
            StatusEventOut(
                id=e.id,
                from_status=ApplicationStatus(e.from_status) if e.from_status else None,
                to_status=ApplicationStatus(e.to_status),
                at=e.at,
                note=e.note,
            )
            for e in (application.status_events or [])
        ]
        files = [
            ClarificationFileOut(
                id=f.id,
                role=f.role,
                original_name=f.original_name,
                content_type=f.content_type,
                uploaded_at=f.uploaded_at,
            )
            for f in (application.clarification_files or [])
        ]
        offer_snapshot = None
        if application.offer_snapshot:
            offer_snapshot = OfferSnapshotOut.model_validate_json(application.offer_snapshot)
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
            decision_reasons_ru=[decision_reason_ru(r) for r in reasons],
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
            stage_due_at=application.stage_due_at,
            clarification_type=(
                ClarificationType(application.clarification_type)
                if application.clarification_type
                else None
            ),
            clarification_message=application.clarification_message,
            clarification_satisfied=bool(application.clarification_satisfied),
            clarification_monthly_payments=(
                to_decimal(application.clarification_monthly_payments)
                if application.clarification_monthly_payments
                else None
            ),
            clarification_obligations_count=application.clarification_obligations_count,
            created_at=application.created_at,
            offer_snapshot=offer_snapshot,
            events=events,
            clarification_files=files,
        )
