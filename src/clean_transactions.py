"""Combine and prepare Online Retail II transaction rows for analysis."""

import json
from pathlib import Path
import sys

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
OUTPUT_DIR = ROOT / "data" / "processed"
DEFAULT_FILE = RAW_DIR / "online_retail_II.xlsx"
REQUIRED_COLUMNS = [
    "Invoice", "StockCode", "Description", "Quantity", "InvoiceDate",
    "Price", "Customer ID", "Country",
]


def find_source() -> Path:
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_FILE
    if source.exists():
        return source
    candidates = sorted(RAW_DIR.glob("*.xlsx"))
    if len(candidates) == 1:
        return candidates[0]
    raise SystemExit(
        f"Could not identify one source workbook in {RAW_DIR}. "
        "Place one .xlsx file there or pass its path as an argument."
    )


def cross_sheet_duplicate_mask(first: pd.DataFrame, second: pd.DataFrame) -> pd.Series:
    """Mark only second-sheet copies that also occur in the first sheet.

    Repeated rows within either individual sheet are retained. Hashes are used
    only to match complete source rows across the two sheets.
    """
    first_hash = pd.util.hash_pandas_object(first, index=False)
    second_hash = pd.util.hash_pandas_object(second, index=False)
    first_counts = first_hash.value_counts()
    second_rank = pd.Series(second_hash).groupby(second_hash).cumcount().to_numpy()
    matching_count = second_hash.map(first_counts).fillna(0).to_numpy()
    return pd.Series(second_rank < matching_count, index=second.index)


def main() -> None:
    source = find_source()
    workbook = pd.ExcelFile(source)
    frames = []
    source_rows = {}
    for sheet in workbook.sheet_names:
        frame = pd.read_excel(workbook, sheet_name=sheet)
        missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
        if missing:
            raise SystemExit(f"Sheet {sheet!r} is missing expected columns: {missing}")
        source_rows[sheet] = len(frame)
        frame["source_sheet"] = sheet
        frames.append(frame)

    overlap_removed = 0
    if len(frames) == 2:
        first, second = frames
        first_source = first[REQUIRED_COLUMNS]
        second_source = second[REQUIRED_COLUMNS]
        duplicate_mask = cross_sheet_duplicate_mask(first_source, second_source)
        overlap_removed = int(duplicate_mask.sum())
        frames[1] = second.loc[~duplicate_mask].copy()

    data = pd.concat(frames, ignore_index=True)
    data = data.rename(
        columns={
            "Invoice": "invoice",
            "StockCode": "stock_code",
            "Description": "description",
            "Quantity": "quantity",
            "InvoiceDate": "invoice_date",
            "Price": "unit_price",
            "Customer ID": "customer_id",
            "Country": "country",
        }
    )
    data["invoice"] = data["invoice"].astype("string")
    data["stock_code"] = data["stock_code"].astype("string")
    data["customer_id"] = pd.to_numeric(data["customer_id"], errors="coerce").astype("Int64")
    data["invoice_date"] = pd.to_datetime(data["invoice_date"], errors="coerce")
    data["is_cancellation"] = data["invoice"].str.startswith("C", na=False).astype("int8")
    data["line_sales"] = data["quantity"] * data["unit_price"]

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (ROOT / "reports").mkdir(parents=True, exist_ok=True)
    output_csv = OUTPUT_DIR / "cleaned_transactions.csv"
    output_audit = ROOT / "reports" / "cleaning_audit.json"
    data.to_csv(output_csv, index=False, na_rep="", date_format="%Y-%m-%d %H:%M:%S")

    audit = {
        "source_file": source.name,
        "source_sheets": source_rows,
        "source_row_count": int(sum(source_rows.values())),
        "cross_sheet_exact_rows_removed": overlap_removed,
        "within_sheet_duplicate_rows_removed": 0,
        "rows_written": int(len(data)),
        "missing_customer_id_rows_retained": int(data["customer_id"].isna().sum()),
        "missing_description_rows_retained": int(data["description"].isna().sum()),
        "negative_quantity_rows_retained": int((data["quantity"] < 0).sum()),
        "zero_or_negative_price_rows_retained": int((data["unit_price"] <= 0).sum()),
        "cancellation_rows_flagged": int(data["is_cancellation"].sum()),
        "cleaning_rules": [
            "Remove exact full-row copies from the second sheet only when the same row appears in the first sheet.",
            "Retain repeated rows within a sheet for investigation rather than silently deleting them.",
            "Retain missing customer IDs and descriptions; downstream analysis can handle them by question.",
            "Retain negative quantities and non-positive prices; flag cancellations and preserve signed line sales.",
        ],
    }
    output_audit.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")

    print(f"Saved cleaned rows: {len(data):,} -> {output_csv}")
    print(f"Exact cross-sheet copies removed: {overlap_removed:,}")
    duplicate_columns = [
        "source_sheet", "invoice", "stock_code", "description", "quantity",
        "invoice_date", "unit_price", "customer_id", "country",
    ]
    print(
        "Within-sheet exact duplicate rows retained: "
        f"{int(data.duplicated(subset=duplicate_columns).sum()):,}"
    )
    print(f"Audit log: {output_audit}")


if __name__ == "__main__":
    main()
