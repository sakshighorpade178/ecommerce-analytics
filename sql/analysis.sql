-- E-commerce Sales and Customer Retention Analysis
-- Run these queries against the SQLite table named transactions.
-- Price is in GBP. Sales below exclude cancellation invoices (invoice starts C)
-- while retaining signed non-cancellation return lines (negative Quantity).

-- 1) Monthly sales and completed invoices
SELECT
    substr(invoice_date, 1, 7) AS month,
    ROUND(SUM(line_sales), 2) AS sales_gbp,
    COUNT(DISTINCT invoice) AS completed_invoices
FROM transactions
WHERE is_cancellation = 0
GROUP BY month
ORDER BY month;

-- 2) Product performance
WITH product_totals AS (
    SELECT stock_code,
           ROUND(SUM(line_sales), 2) AS sales_gbp,
           SUM(quantity) AS units
    FROM transactions
    WHERE is_cancellation = 0
      AND stock_code NOT IN (
          'POST', 'DOT', 'M', 'ADJUST', 'BANK CHARGES',
          'B', 'D', 'S', 'AMAZONFEE', 'GIFT'
      )
    GROUP BY stock_code
), ranked_descriptions AS (
    SELECT stock_code, description,
           ROW_NUMBER() OVER (
               PARTITION BY stock_code
               ORDER BY COUNT(*) DESC, description
           ) AS description_rank
    FROM transactions
    WHERE is_cancellation = 0
      AND description IS NOT NULL
    GROUP BY stock_code, description
)
SELECT product_totals.stock_code,
       ranked_descriptions.description,
       product_totals.sales_gbp,
       product_totals.units
FROM product_totals
LEFT JOIN ranked_descriptions
  ON product_totals.stock_code = ranked_descriptions.stock_code
 AND ranked_descriptions.description_rank = 1
ORDER BY product_totals.sales_gbp DESC
LIMIT 20;

-- 3) Sales by country
SELECT
    country,
    ROUND(SUM(line_sales), 2) AS sales_gbp,
    COUNT(DISTINCT invoice) AS completed_invoices
FROM transactions
WHERE is_cancellation = 0
GROUP BY country
ORDER BY sales_gbp DESC;

-- 4) Identified-customer repeat rate
WITH customer_orders AS (
    SELECT customer_id, COUNT(DISTINCT invoice) AS order_count
    FROM transactions
    WHERE is_cancellation = 0 AND customer_id IS NOT NULL
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS identified_customers,
    SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(
        100.0 * SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*),
        1
    ) AS repeat_customer_rate_pct
FROM customer_orders;

-- 5) Time from first to second completed invoice among customers who returned
WITH customer_invoice_dates AS (
    SELECT customer_id, invoice, MIN(invoice_date) AS order_date
    FROM transactions
    WHERE is_cancellation = 0 AND customer_id IS NOT NULL
    GROUP BY customer_id, invoice
), ranked_orders AS (
    SELECT customer_id, order_date,
           ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date) AS order_rank
    FROM customer_invoice_dates
), first_and_second AS (
    SELECT customer_id,
           MAX(CASE WHEN order_rank = 1 THEN order_date END) AS first_date,
           MAX(CASE WHEN order_rank = 2 THEN order_date END) AS second_date
    FROM ranked_orders
    WHERE order_rank <= 2
    GROUP BY customer_id
    HAVING COUNT(*) = 2
)
SELECT
    ROUND(AVG(julianday(second_date) - julianday(first_date)), 1) AS mean_days_to_second_invoice
FROM first_and_second;

-- 6) Cancellation counts and signed value by month
SELECT
    substr(invoice_date, 1, 7) AS month,
    COUNT(DISTINCT invoice) AS cancellation_invoices,
    ROUND(SUM(line_sales), 2) AS signed_cancellation_value_gbp
FROM transactions
WHERE is_cancellation = 1
GROUP BY month
ORDER BY month;
