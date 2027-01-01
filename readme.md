# Mortgage Amortization Calculator (v1)

A modular mortgage amortization calculator with strict separation of concerns. It uses Python `Decimal` arithmetic for internal financial precision, `sqlite3` for local persistence, and provides both a CLI and a Streamlit web interface sharing the same domain engine.
--
live code: https://mortagecalculator-ntrub2syrgom9r2x22rtpc.streamlit.app/
--
## Architecture

- **`models.py`** — Immutable domain contracts and input validation (`MortgageInput`, `ScheduleRow`, `MortgageSummary`, `PAYMENT_FREQUENCIES`).
- **`calculation.py`** — Pure `Decimal` amortization math (`periodic_payment`, `build_schedule`). No I/O, SQL, or UI dependencies.
- **`db.py`** — SQLite persistence layer with foreign keys, cascade deletes, and exact `TEXT` serialization for `Decimal` values.
- **`exporters.py`** — Output formatting, cent rounding (`ROUND_HALF_UP`), and CSV export helpers.
- **`main.py`** — Interactive CLI entry point.
- **`streamlit.py`** — Web UI entry point with Calculator and Saved Runs tabs.

## V1 Scope & Assumptions

Fixed payment frequencies: annually (1), semi-annually (2), quarterly (4), and monthly (12).

No extra principal payments or escrow/tax layers in v1.

All monetary calculations run unquantized in Decimal; rounding to two decimal places happens only at display/export boundaries.

Monetary and rate values are stored as TEXT in SQLite to avoid binary floating-point drift on read/write round-trips.

## Setup

```bash
python -m venv venv
source venv/bin/activate  # On Windows PowerShell: venv\Scripts\Activate.ps1
pip install -r requirements.txt

## Project Structure

```text
mortage_calculator/
├── models.py
├── calculation.py
├── db.py
├── exporters.py
├── main.py
├── streamlit.py
├── requirements.txt
├── .gitignore
└── README.md
