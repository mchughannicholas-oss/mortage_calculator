import sqlite3
from decimal import Decimal
from pathlib import Path
from models import MortgageInput, MortgageSummary, ScheduleRow

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    principal TEXT NOT NULL,
    annual_rate_pct TEXT NOT NULL,
    term_years INTEGER NOT NULL,
    payments_per_year INTEGER NOT NULL,
    periodic_payment TEXT NOT NULL,
    total_paid TEXT NOT NULL,
    total_interest TEXT NOT NULL,
    total_principal TEXT NOT NULL,
    periods_to_payoff INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS amortization_schedule (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    loan_id INTEGER NOT NULL REFERENCES loans(id) ON DELETE CASCADE,
    period INTEGER NOT NULL,
    opening_balance TEXT NOT NULL,
    payment TEXT NOT NULL,
    interest TEXT NOT NULL,
    principal TEXT NOT NULL,
    closing_balance TEXT NOT NULL,
    UNIQUE(loan_id, period)
);

CREATE INDEX IF NOT EXISTS idx_schedule_loan_period
    ON amortization_schedule(loan_id, period);
"""


def get_connection(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    with conn:
        conn.executescript(SCHEMA_SQL)


def save_calculation(
    conn: sqlite3.Connection,
    loan: MortgageInput,
    summary: MortgageSummary,
    rows: list[ScheduleRow],
) -> int:
    with conn:
        cursor = conn.execute(
            """
            INSERT INTO loans (
                principal, annual_rate_pct, term_years, payments_per_year,
                periodic_payment, total_paid, total_interest,
                total_principal, periods_to_payoff
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(loan.principal),
                str(loan.annual_rate_pct),
                loan.term_years,
                loan.payments_per_year,
                str(summary.periodic_payment),
                str(summary.total_paid),
                str(summary.total_interest),
                str(summary.total_principal),
                summary.periods_to_payoff,
            ),
        )
        loan_id = cursor.lastrowid
        if loan_id is None:
            raise RuntimeError("Failed to retrieve inserted loan ID")

        schedule_params = [
            (
                loan_id,
                row.period,
                str(row.opening_balance),
                str(row.payment),
                str(row.interest),
                str(row.principal),
                str(row.closing_balance),
            )
            for row in rows
        ]
        conn.executemany(
            """
            INSERT INTO amortization_schedule (
                loan_id, period, opening_balance, payment,
                interest, principal, closing_balance
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            schedule_params,
        )
        return loan_id


def list_loans(conn: sqlite3.Connection) -> list[dict[str, str | int]]:
    cursor = conn.execute(
        """
        SELECT id, created_at, principal, annual_rate_pct, term_years,
               payments_per_year, periodic_payment,
               total_paid, total_interest, total_principal, periods_to_payoff
        FROM loans
        ORDER BY id DESC
        """
    )
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def fetch_schedule(conn: sqlite3.Connection, loan_id: int) -> list[ScheduleRow]:
    cursor = conn.execute(
        """
        SELECT period, opening_balance, payment, interest, principal, closing_balance
        FROM amortization_schedule
        WHERE loan_id = ?
        ORDER BY period ASC
        """,
        (loan_id,),
    )
    return [
        ScheduleRow(
            period=period,
            opening_balance=Decimal(opening),
            payment=Decimal(payment),
            interest=Decimal(interest),
            principal=Decimal(principal),
            closing_balance=Decimal(closing),
        )
        for period, opening, payment, interest, principal, closing in cursor.fetchall()
    ]