# E-commerce Sales and Customer Retention Analysis

## Business question

How can a small online retailer understand its historical sales pattern, identify products and markets that contributed sales, and describe repeat purchasing without overstating what transaction data can prove?

## Executive summary

Across the prepared dataset, sales from non-cancellation invoices total **£20.38 million** across **45,336 distinct invoices**. This measure is transaction value, not profit: unit costs are not provided, and signed negative-quantity rows on non-cancellation invoices remain included.

Among **5,881 customers with an ID**, **4,255 (72.4%)** placed at least two completed invoices during the observation period. For those repeat customers, the mean time to a second invoice was **97.5 days** and the median was **56 days**. This is an observed-period repeat-purchase measure, not a causal retention estimate.

The **United Kingdom** contributed **£17.31 million**, about **85%** of the sales measure. The highest month was **November 2011**, at **£1.51 million**. The top product code in the product-only ranking was **22423 (Regency Cakestand 3 Tier)**, at **£331,084**.

The source also contains **8,292 distinct cancellation invoices**. These are reported separately; we have not matched each cancellation invoice to an original purchase, so this count is not described as a cancellation rate.

## Definitions

- **Sales:** sum of Quantity × Price for rows whose invoice does not begin with `C`. Negative quantities on other invoices remain as signed return lines. Prices are in GBP.
- **Completed invoice:** a distinct invoice number not beginning with `C`.
- **Repeat customer:** a customer with a known Customer ID and at least two distinct completed invoices across the observed period.
- **Days to second invoice:** elapsed calendar days between the first and second completed invoice for each repeat customer; the summary reports mean and median across those customers.
- **Product ranking:** sales grouped by StockCode, using the most frequent non-missing description. Postage and adjustment-only stock codes (`POST`, `DOT`, `M`, `ADJUST`, `BANK CHARGES`, `B`, `D`, `S`, `AMAZONFEE`, `GIFT`) are excluded from the product chart, but remain in the overall sales measure.

## Findings and possible actions

1. **Repeat purchasing is present in the identifiable customer records.** Use the observed second-purchase timing to design a reminder or replenishment test. Compare a randomized test group with a holdout group before claiming the campaign caused more repeat purchases.
2. **Sales are concentrated in the UK.** Keep the UK as the primary market for the next analysis. Before investing in international expansion, compare shipping costs, returns, and margins by country; those costs are absent here.
3. **The product ranking can guide a merchandising review.** Review availability and seasonality for the leading product codes, but do not infer profitability or stock shortages without cost and inventory data.
4. **Cancellation invoices warrant a separate operational review.** Inspect their timing and affected products, then ask the business for cancellation reasons. The transaction data alone cannot explain why cancellations occurred.

## Data preparation

- Combined the two source sheets after removing exact full-row copies from the second sheet when the same row appeared in the first sheet.
- Kept same-sheet duplicate rows for investigation rather than deleting them automatically.
- Kept missing Customer IDs and descriptions in the sales data. Customer-level calculations require a known ID.
- Kept negative quantities and non-positive prices; cancellation invoices are flagged separately.
- The prepared CSV contains **1,044,848 rows**. See `cleaning_audit.json` and `data_quality_initial.md` for the row-level audit and source profile.

## Limitations

- The dataset is historical, from December 2009 through December 9, 2011. December 2009 and December 2011 are partial months.
- This is a UK retailer dataset with records for 43 countries; India does not appear in the source data, so it cannot be analyzed or shown as a country with sales.
- After removing cross-sheet copies, **235,287 rows (22.5%)** still have no Customer ID. Repeat-purchase results describe only identifiable customers and may not represent all buyers.
- There are still **11,812 exact duplicate rows within a source sheet**. They were retained because identical lines could represent valid repeated transaction lines; they need business validation before any removal.
- The data does not include unit cost, marketing spend, inventory, delivery cost, cancellation reason, or customer demographics. Profit, campaign ROI, stockout causes, and customer motivations cannot be calculated from these rows.
- Sales are historical transaction values, not a forecast or current market recommendation.

## Reproducibility

Run `src/clean_transactions.py`, `src/load_sqlite.py`, then `src/build_dashboard.py` in that order. SQL definitions are in `sql/analysis.sql`; the interactive dashboard is `dashboard/index.html`.

## 30-second interview explanation

“I analyzed historical transaction data for an online retailer using Python, SQLite, and an interactive dashboard. I first profiled the workbook, then handled exact duplicate rows across its overlapping sheets while preserving same-sheet repeats and missing customer IDs. In SQL, I measured monthly sales, product and country performance, repeat purchasing, and cancellations. I found that 72.4% of customers with an ID made at least two completed purchases in the observed period, and the median time to a second purchase was 56 days. I’d use that timing to design a retention test, while checking costs and campaign results before recommending a rollout. The data is from 2009–2011, has missing customer IDs, and contains no product costs, so the results are historical sales analysis rather than profit or current-market forecasts.”
