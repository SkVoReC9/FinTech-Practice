from dataclasses import dataclass
from decimal import Decimal

from src.client.models import ClientModel
from src.product.models import ProductType
from src.shared.decimal_utils import money, to_decimal


@dataclass
class RuleDecision:
    approved: bool
    reasons: list[str]


class RuleEngine:
    """Deterministic underwriting rules for CREDIT and LOAN."""

    def decide(
        self,
        *,
        product_type: str,
        client: ClientModel,
        future_monthly: Decimal,
    ) -> RuleDecision:
        reasons: list[str] = []
        income = to_decimal(client.income)
        current_load = to_decimal(client.current_load)
        future_monthly = money(future_monthly)

        if client.age < 20 or client.age > 70:
            reasons.append("age_out_of_range")

        if income <= 0:
            reasons.append("income_not_positive")
        else:
            load_ratio = current_load / income
            if load_ratio > Decimal("0.65"):
                reasons.append("current_load_exceeds_65_percent")

            total_load = money(current_load + future_monthly)
            if total_load / income > Decimal("0.75"):
                reasons.append("free_income_below_25_percent")

        if product_type == ProductType.LOAN.value and income < Decimal("20000"):
            reasons.append("loan_income_below_20000")

        return RuleDecision(approved=len(reasons) == 0, reasons=reasons)
