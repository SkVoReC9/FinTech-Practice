from decimal import Decimal

from src.client.models import ClientModel
from src.underwriting.rules import RuleDecision, RuleEngine


class UnderwritingService:
    def __init__(self, engine: RuleEngine | None = None):
        self.engine = engine or RuleEngine()

    def decide(
        self,
        *,
        product_type: str,
        client: ClientModel,
        future_monthly: Decimal,
        skip_edge: bool = False,
    ) -> RuleDecision:
        return self.engine.decide(
            product_type=product_type,
            client=client,
            future_monthly=future_monthly,
            skip_edge=skip_edge,
        )
