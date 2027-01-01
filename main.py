from decimal import Decimal, InvalidOperation
from pathlib import Path
from calculation import build_schedule
from db import fetch_schedule, get_connection, init_db, save_calculation
from exporters import export_schedule_csv, format_summary_lines
from models import MortgageInput, PAYMENT_FREQUENCIES

DB_PATH = Path("mortgage_runs.sqlite3")


def _parse_decimal(raw: str, field_name: str) -> Decimal:
    try:
        return Decimal(raw.strip())
    except InvalidOperation as exc:
        raise ValueError(f"Invalid number for {field_name}: {raw!r}") from exc


def _parse_int(raw: str, field_name: str) -> int:
    cleaned = raw.strip()
    try:
        return int(cleaned)
    except ValueError as exc:
        raise ValueError(f"Invalid integer for {field_name}: {raw!r}") from exc


def _parse_frequency(raw: str) -> int:
    cleaned = raw.strip().lower()
    if not cleaned:
        return PAYMENT_FREQUENCIES["monthly"]

    aliases = {
        "annual": "annually",
        "annually": "annually",
        "1": "annually",
        "semi": "semi-annually",
        "semi-annual": "semi-annually",
        "semi-annually": "semi-annually",
        "semiannual": "semi-annually",
        "2": "semi-annually",
        "quarterly": "quarterly",
        "quartaly": "quarterly",
        "4": "quarterly",
        "monthly": "monthly",
        "12": "monthly",
    }
    canonical = aliases.get(cleaned)
    if canonical is None:
        raise ValueError(
            "Invalid frequency. Choose: annually (1), semi-annually (2), quarterly (4), or monthly (12)."
        )
    return PAYMENT_FREQUENCIES[canonical]


def prompt_mortgage_input() -> MortgageInput:
    principal = _parse_decimal(input("Principal: "), "principal")
    annual_rate_pct = _parse_decimal(input("Annual interest rate (%): "), "annual_rate_pct")
    term_years = _parse_int(input("Term (years): "), "term_years")
    payments_per_year = _parse_frequency(
        input("Payments per year (annually, semi-annually, quarterly, monthly) [monthly]: ")
    )

    return MortgageInput(
        principal=principal,
        annual_rate_pct=annual_rate_pct,
        term_years=term_years,
        payments_per_year=payments_per_year,
    )


def main() -> None:
    try:
        loan = prompt_mortgage_input()
        summary, rows = build_schedule(loan)
    except ValueError as exc:
        print(f"Input error: {exc}")
        return

    print("\n--- Mortgage Summary ---")
    for line in format_summary_lines(summary):
        print(line)

    with get_connection(DB_PATH) as conn:
        init_db(conn)
        loan_id = save_calculation(conn, loan, summary, rows)
        loaded_rows = fetch_schedule(conn, loan_id)
    print(f"\nSaved run to SQLite (loan_id={loan_id}, rows={len(loaded_rows)})")

    export_raw = input("Export schedule to CSV path (leave blank to skip): ").strip()
    if export_raw:
        dest = Path(export_raw)
        export_schedule_csv(rows, dest)
        print(f"Saved schedule to {dest}")


if __name__ == "__main__":
    main()