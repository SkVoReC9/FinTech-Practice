from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.application.repo import ApplicationRepo
from src.application.schemas import ApplicationCreate, ApplicationOut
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
from src.underwriting.service import UnderwritingService

router = APIRouter(prefix="/applications", tags=["applications"])


def get_application_service(db: Session = Depends(get_db)) -> ApplicationService:
    schedule_service = ScheduleService(ScheduleRepo(db))
    contract_service = ContractService(ContractRepo(db), schedule_service)
    return ApplicationService(
        db=db,
        repo=ApplicationRepo(db),
        client_service=ClientService(ClientRepo(db)),
        product_service=ProductService(ProductRepo(db)),
        underwriting_service=UnderwritingService(),
        contract_service=contract_service,
    )


@router.post("", response_model=ApplicationOut, status_code=201)
def create_application(
    payload: ApplicationCreate,
    service: ApplicationService = Depends(get_application_service),
) -> ApplicationOut:
    return service.create(payload)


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
