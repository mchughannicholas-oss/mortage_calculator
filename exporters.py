import csv
import io
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from models import MortgageSummary, ScheduleRow

CENT = Decimal("0.01")


def quantize_money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def schedule_to_dicts(rows: list[ScheduleRow]) -> list[dict[str, str | int]]:
    return [
        {
            "period": row.period,
            "opening_balance": f"{quantize_money(row.opening_balance):.2f}",
            "payment": f"{quantize_money(row.payment):.2f}",
            "interest": f"{quantize_money(row.interest):.2f}",
            "principal": f"{quantize_money(row.principal):.2f}",
            "closing_balance": f"{quantize_money(row.closing_balance):.2f}",
        }
        for row in rows
    ]


def schedule_to_csv_text(rows: list[ScheduleRow]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([
        "period",
        "opening_balance",
        "payment",
        "interest",
        "principal",
        "closing_balance",
    ])
    for row in rows:
        writer.writerow([
            row.period,
            f"{quantize_money(row.opening_balance):.2f}",
            f"{quantize_money(row.payment):.2f}",
            f"{quantize_money(row.interest):.2f}",
            f"{quantize_money(row.principal):.2f}",
            f"{quantize_money(row.closing_balance):.2f}",
        ])
    return buffer.getvalue()


def export_schedule_csv(rows: list[ScheduleRow], output_path: Path) -> None:
    output_path.write_text(schedule_to_csv_text(rows), encoding="utf-8")


def format_summary_lines(summary: MortgageSummary) -> list[str]:
    return [
        f"Base periodic payment : {quantize_money(summary.periodic_payment):.2f}",
        f"Periods to payoff     : {summary.periods_to_payoff}",
        f"Total principal paid  : {quantize_money(summary.total_principal):.2f}",
        f"Total interest paid   : {quantize_money(summary.total_interest):.2f}",
        f"Total paid            : {quantize_money(summary.total_paid):.2f}",
    ]