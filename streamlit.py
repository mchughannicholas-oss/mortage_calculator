from decimal import Decimal, InvalidOperation
from pathlib import Path
import streamlit as st
from calculation import build_schedule
from db import fetch_schedule, get_connection, init_db, list_loans, save_calculation
from exporters import quantize_money, schedule_to_csv_text, schedule_to_dicts
from models import MortgageInput, MortgageSummary, PAYMENT_FREQUENCIES, ScheduleRow

DB_PATH = Path("mortgage_runs.sqlite3")


def _parse_decimal_input(raw: str, label: str) -> Decimal:
    try:
        return Decimal(raw.strip())
    except InvalidOperation as exc:
        raise ValueError(f"Enter a valid number for {label}.") from exc


def _render_results(
    summary: MortgageSummary,
    rows: list[ScheduleRow],
    filename_prefix: str,
) -> None:
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Base Payment", f"{quantize_money(summary.periodic_payment):,.2f}")
    col2.metric("Periods to Payoff", str(summary.periods_to_payoff))
    col3.metric("Total Interest", f"{quantize_money(summary.total_interest):,.2f}")
    col4.metric("Total Paid", f"{quantize_money(summary.total_paid):,.2f}")

    st.download_button(
        label="Download Schedule CSV",
        data=schedule_to_csv_text(rows),
        file_name=f"{filename_prefix}_schedule.csv",
        mime="text/csv",
    )

    st.dataframe(schedule_to_dicts(rows), use_container_width=True, hide_index=True)


def main() -> None:
    st.set_page_config(page_title="Mortgage Amortization Calculator", layout="wide")
    st.title("Mortgage Amortization Calculator")

    with get_connection(DB_PATH) as conn:
        init_db(conn)
        saved_loans = list_loans(conn)

    frequency_names = list(PAYMENT_FREQUENCIES.keys())

    with st.sidebar:
        st.header("Loan Inputs")
        principal_raw = st.text_input("Principal", value="250000")
        rate_raw = st.text_input("Annual Interest Rate (%)", value="6.5")
        term_years = st.number_input("Term (years)", min_value=1, max_value=50, value=30, step=1)
        frequency_label = st.selectbox(
            "Payments per Year",
            options=frequency_names,
            index=frequency_names.index("monthly"),
            format_func=lambda name: name.title(),
        )
        payments_per_year = PAYMENT_FREQUENCIES[frequency_label]
        persist_run = st.checkbox("Save run to SQLite", value=True)
        calculate_clicked = st.button("Calculate Schedule", type="primary")

    tab_calc, tab_history = st.tabs(["Calculator", "Saved Runs"])

    with tab_calc:
        if calculate_clicked:
            try:
                loan = MortgageInput(
                    principal=_parse_decimal_input(principal_raw, "Principal"),
                    annual_rate_pct=_parse_decimal_input(rate_raw, "Annual Interest Rate"),
                    term_years=int(term_years),
                    payments_per_year=payments_per_year,
                )
                summary, rows = build_schedule(loan)
            except ValueError as exc:
                st.error(str(exc))
                return

            loan_id_label = "unsaved"
            if persist_run:
                with get_connection(DB_PATH) as conn:
                    init_db(conn)
                    loan_id = save_calculation(conn, loan, summary, rows)
                loan_id_label = f"loan_{loan_id}"
                st.success(f"Saved calculation as loan_id={loan_id}.")

            _render_results(summary, rows, filename_prefix=loan_id_label)

    with tab_history:
        if not saved_loans:
            st.info("No saved runs yet.")
            return

        st.dataframe(saved_loans, use_container_width=True, hide_index=True)
        selected_id = st.selectbox(
            "Inspect Saved Loan ID",
            options=[int(item["id"]) for item in saved_loans],
        )
        selected_meta = next(item for item in saved_loans if int(item["id"]) == selected_id)

        with get_connection(DB_PATH) as conn:
            loaded_rows = fetch_schedule(conn, selected_id)

        loaded_summary = MortgageSummary(
            periodic_payment=Decimal(str(selected_meta["periodic_payment"])),
            total_paid=Decimal(str(selected_meta["total_paid"])),
            total_interest=Decimal(str(selected_meta["total_interest"])),
            total_principal=Decimal(str(selected_meta["total_principal"])),
            periods_to_payoff=int(selected_meta["periods_to_payoff"]),
        )
        _render_results(loaded_summary, loaded_rows, filename_prefix=f"loan_{selected_id}")


if __name__ == "__main__":
    main()