"""Load cleaned transaction rows into a local SQLite database."""

from pathlib import Path
import sqlite3

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
CSV_FILE = ROOT / "data" / "processed" / "cleaned_transactions.csv"
DB_FILE = ROOT / "data" / "processed" / "retail.db"
CHUNK_SIZE = 100_000


def main() -> None:
    if not CSV_FILE.exists():
        raise SystemExit(
            f"Cleaned data not found: {CSV_FILE}\n"
            "Run python src/clean_transactions.py first."
        )

    if DB_FILE.exists():
        DB_FILE.unlink()

    row_count = 0
    first_chunk = True
    with sqlite3.connect(DB_FILE) as connection:
        for chunk in pd.read_csv(
            CSV_FILE,
            chunksize=CHUNK_SIZE,
            dtype={"invoice": "string", "stock_code": "string", "customer_id": "Int64"},
            parse_dates=["invoice_date"],
        ):
            chunk.to_sql(
                "transactions",
                connection,
                if_exists="replace" if first_chunk else "append",
                index=False,
                chunksize=1_000,
                method="multi",
            )
            row_count += len(chunk)
            first_chunk = False

        connection.execute("CREATE INDEX idx_transactions_date ON transactions(invoice_date)")
        connection.execute("CREATE INDEX idx_transactions_customer ON transactions(customer_id)")
        connection.execute("CREATE INDEX idx_transactions_invoice ON transactions(invoice)")

    print(f"Loaded {row_count:,} rows into {DB_FILE}")
    print("Table: transactions; indexes: invoice_date, customer_id, invoice")


if __name__ == "__main__":
    main()
