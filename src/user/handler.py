from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.client.repo import ClientRepo
from src.client.service import ClientService
from src.shared.db import get_db
from src.user.repo import UserRepo
from src.user.schemas import (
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


@router.get("/{user_id}", response_model=UserOut)
def get_user(
    user_id: str,
    service: UserService = Depends(get_user_service),
) -> UserOut:
    return service.get(user_id)
