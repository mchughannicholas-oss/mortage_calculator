from decimal import Decimal, localcontext
from models import MortgageInput, MortgageSummary, ScheduleRow


def _pow_decimal(base: Decimal, exponent: int) -> Decimal:
    """Compute integer powers using Decimal arithmetic."""
    if exponent == 0:
        return Decimal("1")
    if exponent < 0:
        return Decimal("1") / _pow_decimal(base, -exponent)

    result = Decimal("1")
    factor = base
    exp = exponent
    while exp > 0:
        if exp & 1:
            result *= factor
        exp >>= 1
        if exp > 0:
            factor *= factor
    return result


def periodic_payment(
    principal: Decimal,
    annual_rate_pct: Decimal,
    payments_per_year: int,
    term_years: int,
) -> Decimal:
    """Calculate the base level periodic payment."""
    total_periods = term_years * payments_per_year
    periodic_rate = (annual_rate_pct / Decimal("100")) / Decimal(payments_per_year)

    if periodic_rate == 0:
        return principal / Decimal(total_periods)

    with localcontext() as ctx:
        ctx.prec = max(ctx.prec, 38)
        rate_per_period = (annual_rate_pct / Decimal("100")) / Decimal(payments_per_year)
        growth = _pow_decimal(Decimal("1") + rate_per_period, total_periods)
        denom = Decimal("1") - (Decimal("1") / growth)
        payment = principal * (rate_per_period / denom)
        return +payment


def build_schedule(loan: MortgageInput) -> tuple[MortgageSummary, list[ScheduleRow]]:
    """Generate the amortization schedule and summary totals."""
    total_periods = loan.term_years * loan.payments_per_year
    periodic_rate = (loan.annual_rate_pct / Decimal("100")) / Decimal(loan.payments_per_year)
    base_payment = periodic_payment(
        principal=loan.principal,
        annual_rate_pct=loan.annual_rate_pct,
        payments_per_year=loan.payments_per_year,
        term_years=loan.term_years,
    )

    balance = loan.principal
    rows: list[ScheduleRow] = []

    for period in range(1, total_periods + 1):
        interest = balance * periodic_rate
        planned_principal = base_payment - interest

        if planned_principal <= 0:
            raise ValueError("payment does not cover accrued interest")

        principal_paid = planned_principal if planned_principal < balance else balance
        actual_payment = interest + principal_paid
        closing = balance - principal_paid

        rows.append(
            ScheduleRow(
                period=period,
                opening_balance=balance,
                payment=actual_payment,
                interest=interest,
                principal=principal_paid,
                closing_balance=closing,
            )
        )

        balance = closing
        if balance == 0:
            break

    total_paid = sum((r.payment for r in rows), Decimal("0"))
    total_interest = sum((r.interest for r in rows), Decimal("0"))
    total_principal = sum((r.principal for r in rows), Decimal("0"))

    summary = MortgageSummary(
        periodic_payment=base_payment,
        total_paid=total_paid,
        total_interest=total_interest,
        total_principal=total_principal,
        periods_to_payoff=len(rows),
    )
    return summary, rows