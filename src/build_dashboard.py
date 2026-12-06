"""Build dashboard data and an evidence-based project summary from SQLite."""

import json
from pathlib import Path
import sqlite3
import statistics


ROOT = Path(__file__).resolve().parents[1]
DB_FILE = ROOT / "data" / "processed" / "retail.db"
DASHBOARD_DIR = ROOT / "dashboard"
REPORTS_DIR = ROOT / "reports"


def fetch_rows(connection: sqlite3.Connection, query: str) -> list[dict]:
    return [dict(row) for row in connection.execute(query).fetchall()]


def main() -> None:
    if not DB_FILE.exists():
        raise SystemExit("Database not found. Run python src/load_sqlite.py first.")

    connection = sqlite3.connect(DB_FILE)
    connection.row_factory = sqlite3.Row
    monthly = fetch_rows(
        connection,
        """
        SELECT substr(invoice_date, 1, 7) AS month, country,
               ROUND(SUM(line_sales), 2) AS sales_gbp,
               COUNT(DISTINCT invoice) AS completed_orders,
               SUM(quantity) AS units
        FROM transactions
        WHERE is_cancellation = 0
        GROUP BY month, country
        ORDER BY month, country
        """,
    )
    products = fetch_rows(
        connection,
        """
        WITH product_totals AS (
            SELECT CAST(substr(invoice_date, 1, 4) AS INTEGER) AS year,
                   country, stock_code,
                   ROUND(SUM(line_sales), 2) AS sales_gbp,
                   SUM(quantity) AS units
            FROM transactions
            WHERE is_cancellation = 0
              AND stock_code NOT IN (
                  'POST', 'DOT', 'M', 'ADJUST', 'BANK CHARGES',
                  'B', 'D', 'S', 'AMAZONFEE', 'GIFT'
              )
            GROUP BY year, country, stock_code
        ), ranked_descriptions AS (
            SELECT stock_code, description,
                   ROW_NUMBER() OVER (
                       PARTITION BY stock_code
                       ORDER BY COUNT(*) DESC, description
                   ) AS description_rank
            FROM transactions
            WHERE is_cancellation = 0
              AND description IS NOT NULL
              AND stock_code NOT IN (
                  'POST', 'DOT', 'M', 'ADJUST', 'BANK CHARGES',
                  'B', 'D', 'S', 'AMAZONFEE', 'GIFT'
              )
            GROUP BY stock_code, description
        )
        SELECT product_totals.year, product_totals.country,
               product_totals.stock_code, ranked_descriptions.description,
               product_totals.sales_gbp, product_totals.units
        FROM product_totals
        LEFT JOIN ranked_descriptions
          ON product_totals.stock_code = ranked_descriptions.stock_code
         AND ranked_descriptions.description_rank = 1
        ORDER BY product_totals.year, product_totals.country, product_totals.sales_gbp DESC
        """,
    )
    markets = fetch_rows(
        connection,
        """
        SELECT CAST(substr(invoice_date, 1, 4) AS INTEGER) AS year,
               country, ROUND(SUM(line_sales), 2) AS sales_gbp,
               COUNT(DISTINCT invoice) AS completed_orders
        FROM transactions
        WHERE is_cancellation = 0
        GROUP BY year, country
        ORDER BY year, sales_gbp DESC
        """,
    )
    customer_orders = fetch_rows(
        connection,
        """
        SELECT CAST(substr(invoice_date, 1, 4) AS INTEGER) AS year,
               country, customer_id, COUNT(DISTINCT invoice) AS order_count
        FROM transactions
        WHERE is_cancellation = 0 AND customer_id IS NOT NULL
        GROUP BY year, country, customer_id
        """,
    )
    product_scopes = {}
    for row in products:
        year = str(row["year"])
        country = row["country"]
        for scope in [("all", "all"), (year, "all"), ("all", country), (year, country)]:
            bucket = product_scopes.setdefault(scope, {})
            item = bucket.setdefault(
                row["stock_code"],
                {"stock_code": row["stock_code"], "description": row["description"], "sales_gbp": 0.0, "units": 0},
            )
            item["sales_gbp"] += row["sales_gbp"]
            item["units"] += row["units"]
    product_slices = [
        {
            "year": year,
            "country": country,
            "products": sorted(items.values(), key=lambda item: item["sales_gbp"], reverse=True)[:20],
        }
        for (year, country), items in product_scopes.items()
    ]

    customer_scopes = {}
    for row in customer_orders:
        year = str(row["year"])
        country = row["country"]
        customer = str(int(row["customer_id"]))
        for scope in [("all", "all"), (year, "all"), ("all", country), (year, country)]:
            bucket = customer_scopes.setdefault(scope, {})
            bucket[customer] = bucket.get(customer, 0) + row["order_count"]
    customer_slices = []
    for (year, country), customer_counts in customer_scopes.items():
        identifiable = len(customer_counts)
        repeat = sum(order_count >= 2 for order_count in customer_counts.values())
        customer_slices.append(
            {
                "year": year,
                "country": country,
                "identifiable_customers": identifiable,
                "repeat_customers": repeat,
                "repeat_customer_rate_pct": round(100 * repeat / identifiable, 1) if identifiable else 0,
            }
        )
    cancellations = fetch_rows(
        connection,
        """
        SELECT substr(invoice_date, 1, 7) AS month, country,
               COUNT(DISTINCT invoice) AS cancellation_invoices,
               ROUND(SUM(line_sales), 2) AS signed_cancellation_value_gbp
        FROM transactions
        WHERE is_cancellation = 1
        GROUP BY month, country
        ORDER BY month, country
        """,
    )
    totals = connection.execute(
        """
        SELECT ROUND(SUM(CASE WHEN is_cancellation = 0 THEN line_sales ELSE 0 END), 2),
               COUNT(DISTINCT CASE WHEN is_cancellation = 0 THEN invoice END),
               COUNT(DISTINCT CASE WHEN is_cancellation = 1 THEN invoice END),
               SUM(CASE WHEN is_cancellation = 0 AND quantity < 0 THEN 1 ELSE 0 END),
               SUM(CASE WHEN is_cancellation = 0 AND unit_price <= 0 THEN 1 ELSE 0 END)
        FROM transactions
        """
    ).fetchone()
    known_customer_total = connection.execute(
        """
        WITH per_customer AS (
            SELECT customer_id, COUNT(DISTINCT invoice) AS order_count
            FROM transactions
            WHERE is_cancellation = 0 AND customer_id IS NOT NULL
            GROUP BY customer_id
        )
        SELECT COUNT(*),
               SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END)
        FROM per_customer
        """
    ).fetchone()
    second_order_days = [
        row[0]
        for row in connection.execute(
            """
            WITH customer_invoice_dates AS (
                SELECT customer_id, invoice, MIN(invoice_date) AS order_date
                FROM transactions
                WHERE is_cancellation = 0 AND customer_id IS NOT NULL
                GROUP BY customer_id, invoice
            ), ranked AS (
                SELECT customer_id, order_date,
                       ROW_NUMBER() OVER (
                           PARTITION BY customer_id ORDER BY order_date
                       ) AS order_rank
                FROM customer_invoice_dates
            ), first_and_second AS (
                SELECT customer_id,
                       MAX(CASE WHEN order_rank = 1 THEN order_date END) AS first_date,
                       MAX(CASE WHEN order_rank = 2 THEN order_date END) AS second_date
                FROM ranked
                WHERE order_rank <= 2
                GROUP BY customer_id
                HAVING COUNT(*) = 2
            )
            SELECT julianday(second_date) - julianday(first_date)
            FROM first_and_second
            """
        ).fetchall()
    ]
    connection.close()

    customer_count = int(known_customer_total[0] or 0)
    repeat_count = int(known_customer_total[1] or 0)
    repeat_rate = (100 * repeat_count / customer_count) if customer_count else 0
    summary = {
        "sales_gbp_excluding_cancellation_invoices": float(totals[0] or 0),
        "completed_orders": int(totals[1] or 0),
        "cancellation_invoices": int(totals[2] or 0),
        "identified_customers": customer_count,
        "repeat_customers": repeat_count,
        "repeat_customer_rate_pct": round(repeat_rate, 1),
        "negative_quantity_non_cancellation_rows": int(totals[3] or 0),
        "nonpositive_price_non_cancellation_rows": int(totals[4] or 0),
        "mean_days_to_second_order": round(statistics.mean(second_order_days), 1)
        if second_order_days
        else None,
        "median_days_to_second_order": round(statistics.median(second_order_days), 1)
        if second_order_days
        else None,
        "customers_with_second_order": len(second_order_days),
    }
    payload = {
        "summary": summary,
        "monthly": monthly,
        "product_slices": product_slices,
        "markets": markets,
        "customer_slices": customer_slices,
        "cancellations": cancellations,
    }

    DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    data_js = "window.RETAIL_DASHBOARD_DATA = " + json.dumps(
        payload, ensure_ascii=False, separators=(",", ":")
    ) + ";\n"
    (DASHBOARD_DIR / "dashboard_data.js").write_text(data_js, encoding="utf-8")
    (REPORTS_DIR / "analysis_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )

    total_months = {}
    for row in monthly:
        month = row["month"]
        total_months[month] = total_months.get(month, 0) + row["sales_gbp"]
    peak_month = max(total_months, key=total_months.get)
    product_totals = {}
    for row in products:
        key = row["stock_code"]
        product_totals.setdefault(
            key, {"description": row["description"], "sales_gbp": 0.0}
        )
        product_totals[key]["sales_gbp"] += row["sales_gbp"]
    market_totals = {}
    for row in markets:
        market_totals[row["country"]] = market_totals.get(row["country"], 0.0) + row["sales_gbp"]
    top_product_code = max(product_totals, key=lambda key: product_totals[key]["sales_gbp"])
    top_product = {"stock_code": top_product_code, **product_totals[top_product_code]}
    top_market_name = max(market_totals, key=market_totals.get)
    print(f"Sales excluding cancellation invoices: £{summary['sales_gbp_excluding_cancellation_invoices']:,.2f}")
    print(f"Completed invoices: {summary['completed_orders']:,}")
    print(
        f"Repeat customers: {repeat_count:,} / {customer_count:,} "
        f"({summary['repeat_customer_rate_pct']:.1f}%)"
    )
    print(f"Average days to second order: {summary['mean_days_to_second_order']}")
    print(f"Peak sales month: {peak_month} (£{total_months[peak_month]:,.2f})")
    print(
        "Top product: "
        f"{top_product['stock_code']} — {top_product['description']} "
        f"(£{top_product['sales_gbp']:,.2f})"
    )
    print(f"Top country: {top_market_name} (£{market_totals[top_market_name]:,.2f})")
    print(f"Cancellation invoices: {summary['cancellation_invoices']:,}")
    print(f"Dashboard data written to {DASHBOARD_DIR / 'dashboard_data.js'}")


if __name__ == "__main__":
    main()
