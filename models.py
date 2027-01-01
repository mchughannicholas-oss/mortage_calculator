from dataclasses import dataclass
from decimal import Decimal

PAYMENT_FREQUENCIES: dict[str, int] = {
    "annually": 1,
    "semi-annually": 2,
    "quarterly": 4,
    "monthly": 12,
}
ALLOWED_FREQUENCIES = set(PAYMENT_FREQUENCIES.values())


@dataclass(frozen=True)
class MortgageInput:
    principal: Decimal
    annual_rate_pct: Decimal
    term_years: int
    payments_per_year: int = 12

    def __post_init__(self) -> None:
        if self.principal <= 0:
            raise ValueError("principal must be positive")
        if self.term_years <= 0:
            raise ValueError("term_years must be positive")
        if self.payments_per_year not in ALLOWED_FREQUENCIES:
            raise ValueError(
                "payments_per_year must be one of: 1 (annually), 2 (semi-annually), 4 (quarterly), 12 (monthly)"
            )
        if self.annual_rate_pct < 0:
            raise ValueError("annual_rate_pct cannot be negative")


@dataclass(frozen=True)
class ScheduleRow:
    period: int
    opening_balance: Decimal
    payment: Decimal
    interest: Decimal
    principal: Decimal
    closing_balance: Decimal


@dataclass(frozen=True)
class MortgageSummary:
    periodic_payment: Decimal
    total_paid: Decimal
    total_interest: Decimal
    total_principal: Decimal
    periods_to_payoff: int