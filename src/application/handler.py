from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from src.application.repo import ApplicationRepo
from src.application.schemas import (
    ApplicationCreate,
    ApplicationOut,
    ObligationsClarificationIn,
)
from src.application.service import ApplicationService
from src.client.repo import ClientRepo
from src.client.service import ClientService
from src.contract.repo import ContractRepo
from src.contract.service import ContractService
from src.product.repo import ProductRepo
from src.product.service import ProductService
from src.schedule.repo import ScheduleRepo
from src.schedule.service import ScheduleService
from src.shared.db import get_db
from src.shared.errors import ValidationAppError
from src.underwriting.service import UnderwritingService
from src.user.repo import UserRepo
from src.user.service import UserService

router = APIRouter(prefix="/applications", tags=["applications"])


def get_application_service(db: Session = Depends(get_db)) -> ApplicationService:
    schedule_service = ScheduleService(ScheduleRepo(db))
    contract_service = ContractService(ContractRepo(db), schedule_service)
    client_service = ClientService(ClientRepo(db))
    user_repo = UserRepo(db)
    user_service = UserService(user_repo, client_service)
    return ApplicationService(
        db=db,
        repo=ApplicationRepo(db),
        client_service=client_service,
        product_service=ProductService(ProductRepo(db)),
        underwriting_service=UnderwritingService(),
        contract_service=contract_service,
        user_repo=user_repo,
        user_service=user_service,
    )


@router.post("", response_model=ApplicationOut, status_code=201)
def create_application(
    payload: ApplicationCreate,
    service: ApplicationService = Depends(get_application_service),
) -> ApplicationOut:
    return service.create(payload)


@router.get("", response_model=list[ApplicationOut])
def list_applications(
    client_id: str | None = None,
    service: ApplicationService = Depends(get_application_service),
) -> list[ApplicationOut]:
    if not client_id:
        raise ValidationAppError(
            "client_id query parameter is required",
            code="client_id_required",
        )
    return service.list_for_client(client_id)


@router.get("/{application_id}", response_model=ApplicationOut)
def get_application(
    application_id: str,
    service: ApplicationService = Depends(get_application_service),
) -> ApplicationOut:
    return service.get(application_id)


@router.post("/{application_id}/submit", response_model=ApplicationOut)
def submit_application(
    application_id: str,
    service: ApplicationService = Depends(get_application_service),
) -> ApplicationOut:
    return service.submit(application_id)


@router.post("/{application_id}/conveyor/advance", response_model=ApplicationOut)
def advance_conveyor(
    application_id: str,
    service: ApplicationService = Depends(get_application_service),
) -> ApplicationOut:
    """Advance one conveyor stage (also used by tests / QA to skip delays)."""
    return service.advance_one(application_id)


@router.post("/{application_id}/conveyor/drain", response_model=ApplicationOut)
def drain_conveyor(
    application_id: str,
    service: ApplicationService = Depends(get_application_service),
) -> ApplicationOut:
    """Advance until wait/terminal state (tests and QA)."""
    return service.drain_until_wait(application_id)


@router.post("/{application_id}/clarification/obligations", response_model=ApplicationOut)
def submit_clarification_obligations(
    application_id: str,
    payload: ObligationsClarificationIn,
    service: ApplicationService = Depends(get_application_service),
) -> ApplicationOut:
    return service.submit_clarification_obligations(application_id, payload)


@router.post("/{application_id}/clarification/files", response_model=ApplicationOut)
async def submit_clarification_files(
    application_id: str,
    role: list[str] = Form(...),
    file: list[UploadFile] = File(...),
    service: ApplicationService = Depends(get_application_service),
) -> ApplicationOut:
    if len(file) != len(role):
        raise ValidationAppError(
            "Each uploaded file must have a matching role form field",
            code="file_role_mismatch",
        )
    packed: list[tuple[str, str, bytes, str | None]] = []
    for r, upload in zip(role, file, strict=True):
        content = await upload.read()
        packed.append((r, upload.filename or "file", content, upload.content_type))
    return service.submit_clarification_files(application_id, files=packed)


@router.post("/{application_id}/documents/confirm", response_model=ApplicationOut)
def confirm_documents(
    application_id: str,
    service: ApplicationService = Depends(get_application_service),
) -> ApplicationOut:
    return service.confirm_documents(application_id)


@router.post("/{application_id}/documents/decline", response_model=ApplicationOut)
def decline_documents(
    application_id: str,
    service: ApplicationService = Depends(get_application_service),
) -> ApplicationOut:
    return service.decline_documents(application_id)


@router.post("/{application_id}/disburse", response_model=ApplicationOut)
def disburse_application(
    application_id: str,
    service: ApplicationService = Depends(get_application_service),
) -> ApplicationOut:
    return service.disburse(application_id)


@router.post("/{application_id}/refuse", response_model=ApplicationOut)
def refuse_application(
    application_id: str,
    service: ApplicationService = Depends(get_application_service),
) -> ApplicationOut:
    return service.refuse_by_user(application_id)
