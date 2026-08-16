import uuid

from src.client.models import ClientModel
from src.client.repo import ClientRepo
from src.client.schemas import ClientCreate, ClientOut
from src.shared.decimal_utils import money, to_decimal


class ClientService:
    def __init__(self, repo: ClientRepo):
        self.repo = repo

    def create(self, payload: ClientCreate) -> ClientOut:
        client = ClientModel(
            id=str(uuid.uuid4()),
            full_name=payload.full_name,
            age=payload.age,
            income=str(money(payload.income)),
            current_load=str(money(payload.current_load)),
            credit_rating=payload.credit_rating,
        )
        return self._to_out(self.repo.save(client))

    def get(self, client_id: str) -> ClientOut:
        return self._to_out(self.repo.get_by_id(client_id))

    def get_entity(self, client_id: str) -> ClientModel:
        return self.repo.get_by_id(client_id)

    @staticmethod
    def _to_out(client: ClientModel) -> ClientOut:
        return ClientOut(
            id=client.id,
            full_name=client.full_name,
            age=client.age,
            income=to_decimal(client.income),
            current_load=to_decimal(client.current_load),
            credit_rating=client.credit_rating,
        )
