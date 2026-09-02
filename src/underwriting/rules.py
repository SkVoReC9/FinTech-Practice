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


class DecisionReason(str, Enum):
    """Machine codes stored in application.decision_reasons."""

    AGE_OUT_OF_RANGE = "age_out_of_range"
    AGE_EDGE = "age_edge"
    INCOME_NOT_POSITIVE = "income_not_positive"
    CURRENT_LOAD_EXCEEDS_65_PERCENT = "current_load_exceeds_65_percent"
    CURRENT_LOAD_EDGE = "current_load_edge"
    FREE_INCOME_BELOW_25_PERCENT = "free_income_below_25_percent"
    FREE_INCOME_EDGE = "free_income_edge"
    LOAN_INCOME_BELOW_20000 = "loan_income_below_20000"
    LOAN_INCOME_EDGE = "loan_income_edge"
    IPOTEKA_INCOME_BELOW_100000 = "ipoteka_income_below_100000"
    IPOTEKA_INCOME_EDGE = "ipoteka_income_edge"
    IPOTEKA_FREE_INCOME_BELOW_40_PERCENT = "ipoteka_free_income_below_40_percent"
    IPOTEKA_FREE_INCOME_EDGE = "ipoteka_free_income_edge"
    DOCUMENTS_DECLINED = "documents_declined"
    DOCUMENTS_TTL_EXPIRED = "documents_ttl_expired"
    REJECTED_BY_USER = "rejected_by_user"


DECISION_REASON_RU: dict[str, str] = {
    DecisionReason.AGE_OUT_OF_RANGE.value: "Возраст вне допустимого диапазона (нужен возраст от 20 до 70 лет)",
    DecisionReason.AGE_EDGE.value: "Пограничный возраст — нужны документы о работе",
    DecisionReason.INCOME_NOT_POSITIVE.value: "Доход должен быть больше нуля",
    DecisionReason.CURRENT_LOAD_EXCEEDS_65_PERCENT.value: (
        "Текущая долговая нагрузка слишком высокая (более 65% дохода)"
    ),
    DecisionReason.CURRENT_LOAD_EDGE.value: "Пограничная долговая нагрузка — уточните обязательства",
    DecisionReason.FREE_INCOME_BELOW_25_PERCENT.value: (
        "После платежа по заявке свободного дохода останется меньше 25%"
    ),
    DecisionReason.FREE_INCOME_EDGE.value: (
        "Пограничный свободный доход — уточните обязательства"
    ),
    DecisionReason.LOAN_INCOME_BELOW_20000.value: "Для займа доход должен быть не ниже 20 000 ₽",
    DecisionReason.LOAN_INCOME_EDGE.value: "Пограничный доход для займа — нужна справка 2‑НДФЛ",
    DecisionReason.IPOTEKA_INCOME_BELOW_100000.value: (
        "Для ипотеки доход должен быть не ниже 100 000 ₽"
    ),
    DecisionReason.IPOTEKA_INCOME_EDGE.value: "Пограничный доход для ипотеки — нужна справка 2‑НДФЛ",
    DecisionReason.IPOTEKA_FREE_INCOME_BELOW_40_PERCENT.value: (
        "Для ипотеки свободного дохода останется меньше 40%"
    ),
    DecisionReason.IPOTEKA_FREE_INCOME_EDGE.value: (
        "Пограничная ипотечная нагрузка — нужны документы по залогу и ЕГРН"
    ),
    DecisionReason.DOCUMENTS_DECLINED.value: "Документы по ипотеке отклонены",
    DecisionReason.DOCUMENTS_TTL_EXPIRED.value: "Истёк срок предоставления документов по ипотеке",
    DecisionReason.REJECTED_BY_USER.value: "Клиент отказался от получения денег",
}


def decision_reason_ru(code: str) -> str:
    return DECISION_REASON_RU.get(code, code)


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
    if DecisionReason.AGE_EDGE.value in edge_signals:
        return ClarificationType.WORK_PROOF
    if any(
        s in edge_signals
        for s in (
            DecisionReason.LOAN_INCOME_EDGE.value,
            DecisionReason.IPOTEKA_INCOME_EDGE.value,
        )
    ):
        return ClarificationType.NDFL_2
    if DecisionReason.IPOTEKA_FREE_INCOME_EDGE.value in edge_signals:
        return ClarificationType.COLLATERAL_EGRN
    if any(
        s in edge_signals
        for s in (
            DecisionReason.CURRENT_LOAD_EDGE.value,
            DecisionReason.FREE_INCOME_EDGE.value,
        )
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
            fail_reasons.append(DecisionReason.AGE_OUT_OF_RANGE.value)
        elif 20 <= client.age <= 22 or 68 <= client.age <= 70:
            edge_signals.append(DecisionReason.AGE_EDGE.value)

        if income <= 0:
            fail_reasons.append(DecisionReason.INCOME_NOT_POSITIVE.value)
        else:
            load_ratio = current_load / income
            if load_ratio > Decimal("0.65"):
                fail_reasons.append(DecisionReason.CURRENT_LOAD_EXCEEDS_65_PERCENT.value)
            elif Decimal("0.55") <= load_ratio <= Decimal("0.65"):
                edge_signals.append(DecisionReason.CURRENT_LOAD_EDGE.value)

            total_load = money(current_load + future_monthly)
            total_ratio = total_load / income
            if is_ipoteka:
                if total_ratio >= Decimal("0.60"):
                    fail_reasons.append(
                        DecisionReason.IPOTEKA_FREE_INCOME_BELOW_40_PERCENT.value
                    )
                elif Decimal("0.50") <= total_ratio < Decimal("0.60"):
                    edge_signals.append(DecisionReason.IPOTEKA_FREE_INCOME_EDGE.value)
            else:
                if total_ratio > Decimal("0.75"):
                    fail_reasons.append(DecisionReason.FREE_INCOME_BELOW_25_PERCENT.value)
                elif Decimal("0.65") < total_ratio <= Decimal("0.75"):
                    edge_signals.append(DecisionReason.FREE_INCOME_EDGE.value)

        if product_type == ProductType.LOAN.value:
            if income < Decimal("20000"):
                fail_reasons.append(DecisionReason.LOAN_INCOME_BELOW_20000.value)
            elif income < Decimal("25000"):
                edge_signals.append(DecisionReason.LOAN_INCOME_EDGE.value)

        if is_ipoteka:
            if income < Decimal("100000"):
                fail_reasons.append(DecisionReason.IPOTEKA_INCOME_BELOW_100000.value)
            elif income < Decimal("120000"):
                edge_signals.append(DecisionReason.IPOTEKA_INCOME_EDGE.value)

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
