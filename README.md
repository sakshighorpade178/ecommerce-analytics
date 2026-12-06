# E-commerce Sales and Customer Retention Analysis

An end-to-end data analyst portfolio project using historical online retail transactions. The project uses Python to profile and prepare the data, SQL to answer business questions, and an interactive dashboard to communicate the results.

## Dashboard 
# Demo-https://ecommerce-analytics-bjw5.onrender.com/

The dashboard can be filtered by year and country. The monthly chart can switch between sales and completed invoices. It also compares top products and markets and shows months with the most cancellation invoices.

![Dashboard filtered to 2010, showing monthly sales and leading products](data/images/dashboard-2010-sales.png)

*The dashboard filtered to 2010. Use the filters to compare years, countries, and monthly sales or invoice counts.*

![Dashboard showing country sales and cancellation invoices](data/images/dashboard-country-cancellations.png)

*Country sales ranking and the months with the most cancellation invoices.*

## Business objective

Help a retail team understand:

- How sales and completed invoices change over time.
- Which product codes and countries contribute the most sales.
- How many identifiable customers make repeat purchases and how long a second purchase takes.
- How often cancellation invoices appear and when they occur.

The analysis supports questions for a merchandising, retention, or operations team. It does not estimate profit, explain customer motivations, or prove that a campaign caused a change.

## Key findings

Results are based on the prepared transaction file and the metric definitions below.

| Measure | Finding |
|---|---:|
| Sales from non-cancellation invoices | £20.38 million |
| Completed invoices | 45,336 |
| Identifiable customers | 5,881 |
| Repeat-customer rate among identifiable customers | 72.4% (4,255 of 5,881) |
| Median time to a second invoice | 56 days |
| Mean time to a second invoice | 97.5 days |
| Distinct cancellation invoices | 8,292 |
| Highest-sales month | November 2011: £1.51 million |
| Highest-sales country | United Kingdom: £17.31 million (about 85% of the sales measure) |
| Top product code in the product-only ranking | 22423, Regency Cakestand 3 Tier: £331,084 |

See [`reports/analysis_summary.md`](reports/analysis_summary.md) for interpretation, possible actions, and limitations.

## Dataset

The [UCI Online Retail II dataset](https://archive.ics.uci.edu/dataset/502/online+retail+ii) contains line-item transaction records for a UK-based online retailer from December 1, 2009, through December 9, 2011. The source lists prices in pounds sterling and is licensed under CC BY 4.0. The data contains 43 countries; India does not appear in the transaction records, so it is not an available dashboard filter.

The workbook has two sheets with overlapping dates. The cleaner removes exact full-row copies from the second sheet when the same full row occurs in the first sheet. It preserves repeated rows within each sheet for review.

### Data quality notes

- The cleaned file contains 1,044,848 rows.
- 235,287 rows (about 22.5%) have no Customer ID. These rows remain available for sales analysis; customer-level measures use identified customers only.
- 4,275 rows have no Description. Product analysis uses StockCode and the most frequent available description.
- 11,812 exact duplicate rows within a source sheet remain in the cleaned data because identical line items may require business review before removal.
- Negative quantities and zero or negative prices are retained. Cancellation invoices are separately flagged when the invoice number starts with `C`.
- Product rankings exclude non-product codes used for postage or adjustments. Those lines remain in the overall sales measure.

The complete row counts and handling rules are recorded in [`reports/cleaning_audit.json`](reports/cleaning_audit.json) and [`reports/data_quality_initial.md`](reports/data_quality_initial.md).

## Metric definitions

- **Sales from non-cancellation invoices:** `Quantity × Price` summed for rows whose invoice does not begin with `C`. Negative-quantity lines on non-cancellation invoices remain included as signed returns. Postage and adjustment lines are included in this overall measure.
- **Completed invoice:** one distinct invoice number that does not begin with `C`.
- **Repeat customer:** a customer with a known Customer ID and at least two distinct completed invoices during the observed period.
- **Time to second invoice:** calendar days between a customer's first and second completed invoices. The mean and median are calculated among customers who had a second invoice.
- **Cancellation invoice:** a distinct invoice whose number begins with `C`. This is reported separately and is not treated as a cancellation rate because cancellation invoices have not been matched to their original purchases.
- **Top product:** sales grouped by StockCode. Postage and adjustment-only codes are excluded from the product ranking; they are not removed from the source data or overall sales measure.

## Tools and skills demonstrated

- **Python:** workbook inspection, data cleaning, audit logging, and dashboard data preparation.
- **SQL / SQLite:** aggregations, CTEs, conditional metrics, window functions, and trend analysis.
- **Dashboarding:** interactive year and country filters, KPI summaries, sales trends, product and country rankings, and cancellation views.
- **Communication:** metric definitions, data quality decisions, business recommendations, and limitations.

## Run the project on macOS

### 1. Get the source workbook

Download the workbook from the [UCI dataset page](https://archive.ics.uci.edu/dataset/502/online+retail+ii) and put it in `data/raw/`. The scripts automatically use the workbook if it is the only `.xlsx` file in that folder.

### 2. Set up Python

From the project directory, run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### 3. Profile, clean, and load the data

```bash
python src/profile_data.py
python src/clean_transactions.py
python src/load_sqlite.py
```

The original workbook stays unchanged. The cleaning script creates `data/processed/cleaned_transactions.csv` and the audit log. The loader creates `data/processed/retail.db` with a `transactions` table.

### 4. Run the SQL analysis

Open the database:

```bash
sqlite3 data/processed/retail.db
```

At the SQLite prompt, run the saved queries and exit:

```sql
.read sql/analysis.sql
.quit
```

### 5. Build and open the dashboard

Back at the normal Terminal prompt, run:

```bash
python src/build_dashboard.py
open dashboard/index.html
```

Use the dashboard's year, country, and monthly-view filters to explore the results. After changing or reloading the source data, rerun the cleaning, database loading, and dashboard-building steps in order.

## Project structure

```text
ecommerce-analytics/
├── dashboard/
│   ├── index.html                 # Interactive dashboard
│   └── dashboard_data.js          # Aggregated data used by the dashboard
├── data/
│   ├── images/                    # Dashboard screenshots used above
│   ├── raw/                       # Source workbook; not committed
│   └── processed/                 # Cleaned CSV and SQLite database; not committed
├── reports/
│   ├── analysis_summary.md        # Findings, recommendations, and limitations
│   ├── analysis_summary.json      # Reusable headline metrics
│   ├── cleaning_audit.json        # Cleaning row counts and rules
│   └── data_quality_initial.md    # Initial source profile
├── sql/analysis.sql               # Reproducible analysis queries
├── src/
│   ├── profile_data.py
│   ├── clean_transactions.py
│   ├── load_sqlite.py
│   └── build_dashboard.py
└── requirements.txt
```

## Interview summary

> I analyzed historical transaction data for an online retailer using Python, SQLite, and an interactive dashboard. I profiled the workbook, handled exact duplicate rows across its overlapping sheets, and preserved missing customer IDs and return-related rows where they remained useful. I used SQL to measure sales trends, product and country performance, repeat purchasing, and cancellations. Among customers with an ID, 72.4% made at least two completed purchases in the observed period, and the median time to a second purchase was 56 days. I would use that timing to design a retention test, then compare results with a holdout group. The dataset is historical and has no product costs, so these results describe sales activity rather than profit or current-market conditions.

Adapt this summary in your own words, and be prepared to explain the cleaning rules and metric definitions above.

## Limitations

- The data is historical and ends on December 9, 2011. December 2009 and December 2011 are partial months.
- Customer-level findings exclude rows without a Customer ID and may not represent all buyers.
- Transaction data alone cannot explain why an order was cancelled or why a customer returned.
- Product costs, inventory, shipping expense, marketing spend, and customer demographics are not provided. Profit, campaign ROI, stockouts, and customer motivations cannot be calculated.
- The findings are descriptive. They do not establish causation or forecast current demand.

## Attribution

Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. [https://doi.org/10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D). Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
