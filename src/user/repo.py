from sqlalchemy.orm import Session

from src.shared.errors import NotFoundError
from src.user.models import UserModel


class UserRepo:
    def __init__(self, db: Session):
        self.db = db

    def save(self, user: UserModel) -> UserModel:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_by_id(self, user_id: str) -> UserModel:
        row = self.db.get(UserModel, user_id)
        if row is None:
            raise NotFoundError(f"User {user_id} not found", code="user_not_found")
        return row

    def get_by_email(self, email: str) -> UserModel | None:
        return self.db.query(UserModel).filter(UserModel.email == email).first()

    def get_by_email_or_raise(self, email: str) -> UserModel:
        row = self.get_by_email(email)
        if row is None:
            raise NotFoundError(f"User with email {email} not found", code="user_not_found")
        return row

    def find_by_client_id(self, client_id: str) -> UserModel | None:
        return self.db.query(UserModel).filter(UserModel.client_id == client_id).first()

    def get_by_client_id(self, client_id: str) -> UserModel:
        row = self.find_by_client_id(client_id)
        if row is None:
            raise NotFoundError(
                f"User for client {client_id} not found",
                code="user_not_found",
            )
        return row
