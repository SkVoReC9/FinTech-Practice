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
    """Deterministic underwriting rules for CREDIT, AUTOCREDIT, LOAN, CARD, IPOTEKA.

    AUTOCREDIT uses the same load / free-income rules as CREDIT.
    """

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
        is_ipoteka = product_type == ProductType.IPOTEKA.value

        if client.age < 20 or client.age > 70:
            reasons.append("age_out_of_range")

        if income <= 0:
            reasons.append("income_not_positive")
        else:
            load_ratio = current_load / income
            if load_ratio > Decimal("0.65"):
                reasons.append("current_load_exceeds_65_percent")

            total_load = money(current_load + future_monthly)
            if is_ipoteka:
                if total_load / income >= Decimal("0.60"):
                    reasons.append("ipoteka_free_income_below_40_percent")
            elif total_load / income > Decimal("0.75"):
                reasons.append("free_income_below_25_percent")

        if product_type == ProductType.LOAN.value and income < Decimal("20000"):
            reasons.append("loan_income_below_20000")

        if is_ipoteka and income < Decimal("100000"):
            reasons.append("ipoteka_income_below_100000")

        return RuleDecision(approved=len(reasons) == 0, reasons=reasons)
