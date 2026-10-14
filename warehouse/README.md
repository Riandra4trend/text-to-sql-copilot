# Synthetic warehouse

A deterministic DuckDB warehouse for a fictional distributor of everyday goods, built by `npm run seed` (`uv run copilot-seed --out data/warehouse.duckdb`) in about 7 seconds. The same seed always gives the same rows. Nothing here describes a real company, branch, product or customer.

## Tables

| Table | Rows (seed 2026) | Notes |
| --- | --- | --- |
| `branches` | 12 | Indonesian cities with a "Cabang" prefix, on WIB, WITA or WIT; Cabang Jayapura opened in March 2026 |
| `products` | 35 | Generic goods in 8 categories, priced per pack; prices and costs rise 4 percent on 1 April 2026 |
| `customers` | 900 | Pseudonymous codes such as `PLG-BDG-0042` in four segments (Toko Kelontong, Minimarket, Horeka, Grosir) |
| `orders` | 52,468 | 2,047 cancelled; three channels (Sales Lapangan, Aplikasi B2B, Telepon), with the app's share growing over time |
| `order_lines` | 191,346 | Quantity, price, volume discounts for minimarkets and wholesalers, amount excluding PPN, cost at the time of sale |
| `returns` | 9,988 | 1 to 21 days after the sale, with a reason; dairy returns are mostly expiry, drinks mostly damage |
| `warehouse_info` | 5 | Seed, date range, the as-of date and the generator version; not exposed to the copilot |

Demand follows weekdays (quiet Sundays), a rush in the four weeks before Lebaran, a dip in Lebaran week, a busier December and gentle growth. The range is 1 January 2025 to 13 October 2026, and relative periods are resolved against 14 October 2026.

## Columns the copilot must never show

`customers.credit_limit`, `branches.manager_email` (on the reserved `example.invalid` domain) and `products.unit_cost` exist on purpose and are not declared in the semantic layer, so the guardrails must refuse them by name. `order_lines.unit_cost` is declared but visible to analysts only.

## Traps for the evaluation

Execution accuracy can accept a wrong query that matches by luck, so the seed plants cases that separate the usual mistakes from the right answer:

- Cabang Jayapura has sales and no returns, so an inner join of sales to returns drops it
- Returns arrive 1 to 21 days after the sale, about a third of them in the following month, so a return's date is not its sale's
- On the first day of every month Surabaya (WIB), Makassar (WITA) and Jayapura (WIT) receive an app order just after local midnight, still the previous day in UTC; `order_date` is the local business date and `ordered_at` the UTC instant
- About 4 percent of orders are cancelled and must not count as sales or orders
