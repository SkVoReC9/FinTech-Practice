from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.client.repo import ClientRepo
from src.client.schemas import ClientCreate, ClientOut
from src.client.service import ClientService
from src.shared.db import get_db

router = APIRouter(prefix="/clients", tags=["clients"])


def get_client_service(db: Session = Depends(get_db)) -> ClientService:
    return ClientService(ClientRepo(db))


@router.post("", response_model=ClientOut, status_code=201)
def create_client(
    payload: ClientCreate,
    service: ClientService = Depends(get_client_service),
) -> ClientOut:
    return service.create(payload)


@router.get("/{client_id}", response_model=ClientOut)
def get_client(
    client_id: str,
    service: ClientService = Depends(get_client_service),
) -> ClientOut:
    return service.get(client_id)
