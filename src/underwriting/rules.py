from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum

from src.application.models import ClarificationType
from src.client.models import ClientModel
from src.product.models import ProductType
from src.shared.decimal_utils import money, to_decimal


class Verdict(str, Enum):
    PASS = "PASS"
    EDGE = "EDGE"
    FAIL = "FAIL"


@dataclass
class RuleDecision:
    verdict: Verdict
    reasons: list[str] = field(default_factory=list)
    edge_signals: list[str] = field(default_factory=list)
    clarification_type: ClarificationType | None = None

    @property
    def approved(self) -> bool:
        """Backward-compatible: hard approve only on PASS."""
        return self.verdict == Verdict.PASS


CLARIFICATION_MESSAGES: dict[ClarificationType, str] = {
    ClarificationType.WORK_PROOF: (
        "Пограничный возраст: загрузите документы о работе (PDF, JPEG или Word)."
    ),
    ClarificationType.NDFL_2: (
        "Пограничный доход: загрузите справку 2-НДФЛ (PDF или Word)."
    ),
    ClarificationType.OBLIGATIONS: (
        "Пограничные обязательства: укажите точные ежемесячные платежи и количество обязательств."
    ),
    ClarificationType.COLLATERAL_EGRN: (
        "Пограничная ипотечная нагрузка: загрузите документы по залогу жилья и выписку ЕГРН "
        "(PDF, JPEG или Word)."
    ),
}


def clarification_type_for_signals(
    edge_signals: list[str],
    *,
    product_type: str,
) -> ClarificationType | None:
    if not edge_signals:
        return None
    if "age_edge" in edge_signals:
        return ClarificationType.WORK_PROOF
    if any(s in edge_signals for s in ("loan_income_edge", "ipoteka_income_edge")):
        return ClarificationType.NDFL_2
    if "ipoteka_free_income_edge" in edge_signals:
        return ClarificationType.COLLATERAL_EGRN
    if any(
        s in edge_signals
        for s in ("current_load_edge", "free_income_edge")
    ):
        if product_type == ProductType.IPOTEKA.value:
            return ClarificationType.COLLATERAL_EGRN
        return ClarificationType.OBLIGATIONS
    return None


class RuleEngine:
    """Deterministic underwriting: PASS / EDGE / FAIL for the credit conveyor."""

    def decide(
        self,
        *,
        product_type: str,
        client: ClientModel,
        future_monthly: Decimal,
        skip_edge: bool = False,
    ) -> RuleDecision:
        fail_reasons: list[str] = []
        edge_signals: list[str] = []
        income = to_decimal(client.income)
        current_load = to_decimal(client.current_load)
        future_monthly = money(future_monthly)
        is_ipoteka = product_type == ProductType.IPOTEKA.value

        if client.age < 20 or client.age > 70:
            fail_reasons.append("age_out_of_range")
        elif 20 <= client.age <= 22 or 68 <= client.age <= 70:
            edge_signals.append("age_edge")

        if income <= 0:
            fail_reasons.append("income_not_positive")
        else:
            load_ratio = current_load / income
            if load_ratio > Decimal("0.65"):
                fail_reasons.append("current_load_exceeds_65_percent")
            elif Decimal("0.55") <= load_ratio <= Decimal("0.65"):
                edge_signals.append("current_load_edge")

            total_load = money(current_load + future_monthly)
            total_ratio = total_load / income
            if is_ipoteka:
                if total_ratio >= Decimal("0.60"):
                    fail_reasons.append("ipoteka_free_income_below_40_percent")
                elif Decimal("0.50") <= total_ratio < Decimal("0.60"):
                    edge_signals.append("ipoteka_free_income_edge")
            else:
                if total_ratio > Decimal("0.75"):
                    fail_reasons.append("free_income_below_25_percent")
                elif Decimal("0.65") < total_ratio <= Decimal("0.75"):
                    edge_signals.append("free_income_edge")

        if product_type == ProductType.LOAN.value:
            if income < Decimal("20000"):
                fail_reasons.append("loan_income_below_20000")
            elif income < Decimal("25000"):
                edge_signals.append("loan_income_edge")

        if is_ipoteka:
            if income < Decimal("100000"):
                fail_reasons.append("ipoteka_income_below_100000")
            elif income < Decimal("120000"):
                edge_signals.append("ipoteka_income_edge")

        if fail_reasons:
            return RuleDecision(verdict=Verdict.FAIL, reasons=fail_reasons)

        if edge_signals and not skip_edge:
            ctype = clarification_type_for_signals(edge_signals, product_type=product_type)
            return RuleDecision(
                verdict=Verdict.EDGE,
                reasons=list(edge_signals),
                edge_signals=edge_signals,
                clarification_type=ctype,
            )

        return RuleDecision(verdict=Verdict.PASS, reasons=[])
