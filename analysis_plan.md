# Analysis plan

## Stakeholder and decision

The owner of a UK online retailer wants to prioritize sales and retention opportunities. This analysis will identify historical patterns and candidate actions; it cannot establish why customers behaved as they did because the data contains transactions, not marketing exposure, costs, or customer feedback.

## Questions and measures

| Question | Main measures | Useful breakdowns |
|---|---|---|
| Are sales growing or seasonal? | Net sales, completed orders, units | Month, year |
| Are customers returning? | Repeat-customer rate, days to second order | First-purchase month, country |
| What drives revenue? | Net sales, units, order count | Product, country |
| How material are returns/cancellations? | Cancelled invoice count, returned units/value | Month, product |

## Data quality checks

- Duplicate transaction rows and duplicate invoice/product lines.
- Missing customer IDs and descriptions.
- Non-positive quantities and prices; cancellation invoice conventions.
- Date parsing, overlapping workbook sheets, and boundary dates.
- Currency/units: prices are expected to be in GBP, but confirm in source documentation.

## Decisions to document

- Whether cancellation rows are excluded or netted from sales.
- Whether customer retention excludes records without customer IDs.
- Whether multi-line invoices count once as an order.
- How the two year sheets are combined and deduplicated.

## Deliverable standard

Dashboard: KPI row, monthly trend, top products/countries, and customer repeat view. Report: three to five findings, each with a metric, period, and caveat, followed by specific recommendations and limitations.
