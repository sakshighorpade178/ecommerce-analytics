from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FILE = ROOT / "data" / "raw" / "online_retail_II.xlsx"


def main() -> None:
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_FILE
    if not source.exists():
        candidates = sorted((ROOT / "data" / "raw").glob("*.xlsx"))
        if len(candidates) == 1:
            source = candidates[0]
        else:
            raise SystemExit(
                f"Dataset not found: {source}\n"
                "Place one .xlsx workbook in data/raw/, or pass its path as an argument."
            )

    workbook = pd.ExcelFile(source)
    print(f"Workbook: {source}")
    print(f"Sheets: {workbook.sheet_names}")

    frames = []
    sheet_dates = []
    for sheet in workbook.sheet_names:
        frame = pd.read_excel(workbook, sheet_name=sheet)
        print(f"\n## {sheet}")
        print(f"Rows: {len(frame):,}; columns: {len(frame.columns)}")
        print("Columns:", list(frame.columns))
        print("Missing values:")
        print(frame.isna().sum().to_string())
        print("Data types:")
        print(frame.dtypes.to_string())
        date_col = next((c for c in frame.columns if c.lower() == "invoicedate"), None)
        if date_col:
            sheet_dates.append((sheet, frame[date_col].min(), frame[date_col].max()))
        frames.append(frame)

    combined = pd.concat(frames, ignore_index=True)
    invoice_col = next((c for c in combined.columns if c.lower() == "invoice"), None)
    if invoice_col:
        invoice_text = combined[invoice_col].astype("string")
        cancellation = invoice_text.str.startswith("C", na=False)
        print(f"\nCombined rows: {len(combined):,}")
        print(f"Cancellation rows (invoice starts with C): {int(cancellation.sum()):,}")
        quantity_col = next(
            (c for c in combined.columns if c.lower() == "quantity"), None
        )
        price_col = next((c for c in combined.columns if c.lower() == "price"), None)
        date_col = next(
            (c for c in combined.columns if c.lower() == "invoicedate"), None
        )
        if date_col:
            print("Date ranges by sheet:")
            for sheet, start, end in sheet_dates:
                print(f"  {sheet}: {start} to {end}")
        if quantity_col:
            quantity = combined[quantity_col]
            print(
                "Quantity rows: "
                f"negative={int((quantity < 0).sum()):,}, "
                f"zero={int((quantity == 0).sum()):,}, "
                f"positive={int((quantity > 0).sum()):,}"
            )
            print(
                "Cancellation quantity signs: "
                f"negative={int((cancellation & (quantity < 0)).sum()):,}, "
                f"zero={int((cancellation & (quantity == 0)).sum()):,}, "
                f"positive={int((cancellation & (quantity > 0)).sum()):,}"
            )
        if price_col:
            price = combined[price_col]
            print(
                "Price rows: "
                f"negative={int((price < 0).sum()):,}, "
                f"zero={int((price == 0).sum()):,}, "
                f"positive={int((price > 0).sum()):,}"
            )
    print(
        f"Exact duplicate rows across combined sheets: {int(combined.duplicated().sum()):,}"
    )
    if len(frames) == 2 and list(frames[0].columns) == list(frames[1].columns):
        first_hashes = pd.util.hash_pandas_object(frames[0], index=False)
        second_hashes = pd.util.hash_pandas_object(frames[1], index=False)
        first_counts = first_hashes.value_counts()
        second_counts = second_hashes.value_counts()
        shared = first_counts.index.intersection(second_counts.index)
        overlap_copies = sum(
            min(int(first_counts[h]), int(second_counts[h])) for h in shared
        )
        print(f"Identical rows appearing in both sheets: {overlap_copies:,}")
    print(
        "\nThis is a raw-source profile. Cleaning rules and outputs are documented separately."
    )


if __name__ == "__main__":
    main()
