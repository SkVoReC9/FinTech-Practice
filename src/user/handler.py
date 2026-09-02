from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.application.handler import get_application_service
from src.application.schemas import ApplicationOut
from src.application.service import ApplicationService
from src.client.repo import ClientRepo
from src.client.service import ClientService
from src.shared.db import get_db
from src.user.repo import UserRepo
from src.user.schemas import (
    BalanceTopUpIn,
    UserLogin,
    UserLoginOut,
    UserOut,
    UserRecover,
    UserRecoverOut,
    UserRegister,
    UserRegisterOut,
)
from src.user.service import UserService

router = APIRouter(prefix="/users", tags=["users"])


def get_user_service(db: Session = Depends(get_db)) -> UserService:
    return UserService(UserRepo(db), ClientService(ClientRepo(db)))


@router.post("/register", response_model=UserRegisterOut, status_code=201)
def register_user(
    payload: UserRegister,
    service: UserService = Depends(get_user_service),
) -> UserRegisterOut:
    return service.register(payload)


@router.post("/login", response_model=UserLoginOut)
def login_user(
    payload: UserLogin,
    service: UserService = Depends(get_user_service),
) -> UserLoginOut:
    return service.login(payload)


@router.post("/recover", response_model=UserRecoverOut)
def recover_user(
    payload: UserRecover,
    service: UserService = Depends(get_user_service),
) -> UserRecoverOut:
    return service.recover(payload)


@router.get("/{user_id}/applications", response_model=list[ApplicationOut])
def list_user_applications(
    user_id: str,
    service: ApplicationService = Depends(get_application_service),
) -> list[ApplicationOut]:
    return service.list_for_user(user_id)


@router.get("/{user_id}", response_model=UserOut)
def get_user(
    user_id: str,
    service: UserService = Depends(get_user_service),
) -> UserOut:
    return service.get(user_id)


@router.post("/{user_id}/payment-balance/top-up", response_model=UserOut)
def top_up_payment_balance(
    user_id: str,
    payload: BalanceTopUpIn,
    service: UserService = Depends(get_user_service),
) -> UserOut:
    return service.top_up_payment_balance(user_id, payload.amount)
