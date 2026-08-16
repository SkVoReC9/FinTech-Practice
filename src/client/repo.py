from sqlalchemy.orm import Session

from src.client.models import ClientModel
from src.shared.errors import NotFoundError


class ClientRepo:
    def __init__(self, db: Session):
        self.db = db

    def save(self, client: ClientModel) -> ClientModel:
        self.db.add(client)
        self.db.commit()
        self.db.refresh(client)
        return client

    def get_by_id(self, client_id: str) -> ClientModel:
        row = self.db.get(ClientModel, client_id)
        if row is None:
            raise NotFoundError(f"Client {client_id} not found", code="client_not_found")
        return row
