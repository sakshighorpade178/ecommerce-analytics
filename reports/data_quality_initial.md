# Initial data quality profile

Source: `data/raw/online-retail-ii.xlsx`, UCI Online Retail II workbook. The profile reads both sheets and does not alter or delete any rows.

## What we found

- The workbook has two sheets and 1,067,371 transaction rows in total: 525,461 in `Year 2009-2010` and 541,910 in `Year 2010-2011`.
- There are 243,007 missing Customer ID values (about 22.8%). Customer-level metrics must be limited to identifiable customers, and that limitation should be stated.
- There are 4,382 missing Description values (2,928 and 1,454 by sheet). Product analysis should group by StockCode and avoid silently deleting these rows.
- 19,494 invoices begin with `C`, the cancellation marker used in the source.
- 34,335 rows were flagged as exact duplicates across the combined sheets. This is a review count, not a recommendation to delete them; repeated same-item invoice lines must be investigated before deduplication.
- The sheet date ranges overlap from December 1 through December 9, 2010. A hash comparison found 22,523 identical row instances represented in both sheets, so combining the sheets without an overlap rule would double-count some transactions.
- There are 22,950 negative-quantity rows. Of the cancellation rows, 19,493 have negative quantity and one has positive quantity, so cancellation status cannot be inferred from quantity sign alone.
- There are 6,202 rows with zero Price and 5 with negative Price. Sales metrics need an explicit rule for these records.

## Cleaning decisions still to make

1. Resolve the overlapping sheet period and avoid counting identical cross-sheet rows twice.
2. Inspect zero and negative Price values and how they relate to cancellations and special transaction rows.
3. Decide how to calculate sales and returns after inspecting those patterns.
4. Preserve missing Customer IDs for sales analysis; exclude them only where customer identity is required.

## Cleaning run

The reproducible cleaner removed 22,523 exact full-row copies from the second sheet when the same rows appeared in the first sheet. It retained same-sheet duplicates and retained rows with missing IDs/descriptions, negative quantities, or non-positive prices. It flagged cancellation invoices and calculated signed line sales. The resulting CSV contains 1,044,848 rows. See `cleaning_audit.json` for the full counts.

All findings describe this historical dataset. Cleaning does not imply the source values are error-free; the flagged records remain available for analysis.
