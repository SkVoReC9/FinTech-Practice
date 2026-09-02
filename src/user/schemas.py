from decimal import Decimal

from pydantic import BaseModel, Field


class UserRegister(BaseModel):
    email: str = Field(min_length=1, max_length=256)
    full_name: str = Field(min_length=1, max_length=256)
    age: int = Field(ge=18, le=100)
    income: Decimal = Field(ge=0)
    obligations: Decimal = Field(ge=0)


class UserLogin(BaseModel):
    email: str = Field(min_length=1, max_length=256)
    secret_code: str = Field(min_length=1, max_length=32)


class UserRecover(BaseModel):
    email: str = Field(min_length=1, max_length=256)


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str
    age: int
    income: Decimal
    obligations: Decimal
    balance: Decimal
    payment_balance: Decimal
    client_id: str

    model_config = {"from_attributes": True}


class BalanceTopUpIn(BaseModel):
    amount: Decimal = Field(gt=0)


class PayFromBalanceIn(BaseModel):
    amount: Decimal = Field(gt=0)
    user_id: str


class UserRegisterOut(BaseModel):
    user: UserOut
    secret_code: str
    client_id: str


class UserLoginOut(BaseModel):
    user: UserOut


class UserRecoverOut(BaseModel):
    user: UserOut
    secret_code: str
