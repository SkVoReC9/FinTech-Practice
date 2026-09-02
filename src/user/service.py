import hashlib
import hmac
import secrets
import string
import uuid
from datetime import UTC, datetime

from decimal import Decimal

from src.client.schemas import ClientCreate
from src.client.service import ClientService
from src.shared.decimal_utils import money, to_decimal
from src.shared.errors import AppError, ConflictError, ValidationAppError
from src.shared.logging_setup import get_logger
from src.user.models import UserModel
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

_SECRET_ALPHABET = string.ascii_uppercase + string.digits
_SECRET_LENGTH = 8
_SALT_BYTES = 16
logger = get_logger("user")


class UserService:
    def __init__(self, repo: UserRepo, client_service: ClientService):
        self.repo = repo
        self.client_service = client_service
        # Session is client-side for now (no JWT).

    def register(self, payload: UserRegister) -> UserRegisterOut:
        email = payload.email.strip().lower()
        if self.repo.get_by_email(email) is not None:
            raise ConflictError(
                f"Email {email} is already registered",
                code="email_already_registered",
            )

        client = self.client_service.create(
            ClientCreate(
                full_name=payload.full_name,
                age=payload.age,
                income=payload.income,
                current_load=payload.obligations,
                credit_rating=700,
            )
        )

        secret_code = self._generate_secret_code()
        user = UserModel(
            id=str(uuid.uuid4()),
            email=email,
            secret_code_hash=self._hash_secret_code(secret_code),
            full_name=payload.full_name,
            age=payload.age,
            income=str(money(payload.income)),
            obligations=str(money(payload.obligations)),
            balance="0.00",
            payment_balance="0.00",
            client_id=client.id,
            created_at=datetime.now(UTC).isoformat(),
        )
        saved = self.repo.save(user)
        logger.info(
            "user_registered user_id=%s email=%s client_id=%s",
            saved.id,
            email,
            client.id,
        )
        return UserRegisterOut(
            user=self._to_out(saved),
            secret_code=secret_code,
            client_id=client.id,
        )

    def login(self, payload: UserLogin) -> UserLoginOut:
        email = payload.email.strip().lower()
        user = self.repo.get_by_email(email)
        if user is None or not self._verify_secret_code(payload.secret_code, user.secret_code_hash):
            logger.warning("user_login_failed email=%s", email)
            raise AppError("Invalid email or secret code", code="invalid_credentials", status_code=401)
        logger.info("user_login_ok user_id=%s email=%s", user.id, email)
        return UserLoginOut(user=self._to_out(user))

    def recover(self, payload: UserRecover) -> UserRecoverOut:
        email = payload.email.strip().lower()
        user = self.repo.get_by_email_or_raise(email)
        secret_code = self._generate_secret_code()
        user.secret_code_hash = self._hash_secret_code(secret_code)
        saved = self.repo.save(user)
        logger.info("user_recovered user_id=%s email=%s", saved.id, email)
        return UserRecoverOut(user=self._to_out(saved), secret_code=secret_code)

    def get(self, user_id: str) -> UserOut:
        return self._to_out(self.repo.get_by_id(user_id))

    def get_entity(self, user_id: str) -> UserModel:
        return self.repo.get_by_id(user_id)

    def top_up_payment_balance(self, user_id: str, amount: Decimal) -> UserOut:
        user = self.repo.get_by_id(user_id)
        addition = money(amount)
        if addition <= Decimal("0"):
            raise ValidationAppError("amount must be positive", code="invalid_amount")
        user.payment_balance = str(money(to_decimal(user.payment_balance) + addition))
        saved = self.repo.save(user)
        logger.info(
            "payment_balance_top_up user_id=%s addition=%s payment_balance=%s",
            saved.id,
            addition,
            saved.payment_balance,
        )
        return self._to_out(saved)

    def credit_loan_balance(self, user_id: str, amount: Decimal) -> UserOut:
        user = self.repo.get_by_id(user_id)
        addition = money(amount)
        user.balance = str(money(to_decimal(user.balance) + addition))
        saved = self.repo.save(user)
        logger.info(
            "loan_balance_credited user_id=%s addition=%s balance=%s",
            saved.id,
            addition,
            saved.balance,
        )
        return self._to_out(saved)

    def debit_payment_balance(
        self,
        user_id: str,
        amount: Decimal,
        *,
        allow_negative: bool = False,
    ) -> UserOut:
        user = self.repo.get_by_id(user_id)
        due = money(amount)
        available = to_decimal(user.payment_balance)
        if not allow_negative and available < due:
            raise ConflictError(
                "Insufficient payment balance",
                code="insufficient_payment_balance",
            )
        user.payment_balance = str(money(available - due))
        saved = self.repo.save(user)
        logger.info(
            "payment_balance_debited user_id=%s amount=%s payment_balance=%s allow_negative=%s",
            saved.id,
            due,
            saved.payment_balance,
            allow_negative,
        )
        return self._to_out(saved)

    @staticmethod
    def _generate_secret_code() -> str:
        return "".join(secrets.choice(_SECRET_ALPHABET) for _ in range(_SECRET_LENGTH))

    @staticmethod
    def _hash_secret_code(secret_code: str, salt: str | None = None) -> str:
        if salt is None:
            salt = secrets.token_hex(_SALT_BYTES)
        digest = hashlib.sha256(f"{salt}{secret_code}".encode("utf-8")).hexdigest()
        return f"{salt}${digest}"

    @staticmethod
    def _verify_secret_code(secret_code: str, stored: str) -> bool:
        try:
            salt, _digest = stored.split("$", 1)
        except ValueError:
            return False
        expected = UserService._hash_secret_code(secret_code, salt=salt)
        return hmac.compare_digest(expected, stored)

    @staticmethod
    def _to_out(user: UserModel) -> UserOut:
        return UserOut(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            age=user.age,
            income=to_decimal(user.income),
            obligations=to_decimal(user.obligations),
            balance=to_decimal(getattr(user, "balance", None) or "0.00"),
            payment_balance=to_decimal(getattr(user, "payment_balance", None) or "0.00"),
            client_id=user.client_id,
        )
