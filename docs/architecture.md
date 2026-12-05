# Architecture

Text-to-SQL Copilot answers business questions from a governed semantic layer and refuses unsafe SQL. This document describes the components, how a question flows through them, and the decisions behind them. Everything runs on one machine against a synthetic DuckDB warehouse; nothing calls a network unless a model provider is configured on purpose.

## Components

| Component | Path | Responsibility |
| --- | --- | --- |
| Synthetic warehouse | `warehouse/retail_warehouse/` | Deterministic seed of a retail and distribution business: 12 branches on WIB, WITA and WIT time, 35 generic products in 8 categories, 900 pseudonymous trade customers, 52,468 orders, 191,346 order lines and 9,988 returns from 1 January 2025 to 13 October 2026, written as CSV and loaded with `COPY` |
| Semantic layer | `semantic/*.yaml`, `copilot/sql_copilot/semantic/` | Entities and the only columns the copilot may see, many-to-one joins declared as column references, 11 measures with owners and bilingual definitions, 9 dimensions with members, 5 time grains, 14 relative periods, 3 roles and 5 row policies; loaded into frozen Pydantic models and cross-checked against itself and against the warehouse catalogue |
| Language | `copilot/sql_copilot/nlp/` | Normalisation (case, accents, Indonesian abbreviations and suffixes, `s/d`), language detection, a plain-Python BM25 index over the layer, and the schema slice a model may see |
| Planner | `copilot/sql_copilot/planner/` | Explicit and relative periods, phrase segmentation by dynamic programming, plans or handovers with a reason, and the SQL compiler |
| Guardrails | `copilot/sql_copilot/guardrails/` | Statement checks, table names resolved the way DuckDB resolves them with the governed names reserved, table and function allow-lists, column resolution with every column read by name, join checks, the relation rewrite (visible columns and row-level security), LIMIT, and the cost guard |
| Execution | `copilot/sql_copilot/execution/` | The hardened read-only connection, the timed executor and the LRU result cache |
| Model adapters | `copilot/sql_copilot/llm/` | The adapter protocol, prompts built from the slice, SQL extraction, a scripted adapter for tests and the demo, and an OpenAI-compatible client on the standard library |
| Answers | `copilot/sql_copilot/answer/`, `respond.py` | Typed columns, a rule-based chart suggestion, a headline and an explanation written by code, lineage, notices, trace |
| Evaluation | `copilot/sql_copilot/evaluation/`, `eval/` | Gold questions, guardrail attack cases, execution accuracy and the report |
| API | `api/copilot_api/` | FastAPI routes, the error envelope, request ids, demo personas, history, read-only views of the layer and the policy, and the built web app |
| Web | `web/` | The analytics workspace, the semantic model with its ERD, the guardrail policy with a live check, and the evaluation report |

## How a question flows

```
question --> normalise --> segment and plan -+-> compile from the semantic layer --+
                                             |                                     |
                                             +-> handover --> retrieve slice -->   |
                                                 model writes SQL (max 3 tries)    |
                                                                                   v
              answer <-- execute with timeout <-- price with EXPLAIN <-- guardrails (any author)
```

1. **Normalise.** `nlp/normalise.py` folds case and accents, expands governed abbreviations (`brp`, `bln`, `cab`, `rata2`), strips the Indonesian suffixes `-nya`, `-lah` and `-kah` when the stem is a known word, and detects the language from governed marker words
2. **Periods.** `planner/periods.py` finds explicit dates, months, quarters, years and ranges ("januari sampai maret 2025") and resolves relative periods against the warehouse's as-of date, 14 October 2026 in the demo
3. **Segment.** `planner/matcher.py` explains the remaining words with the vocabulary built from the layer and the warehouse's members, choosing the segmentation with the fewest unexplained words
4. **Plan or hand over.** `planner/planner.py` builds a plan (measures, dimensions, grain, period, member filters, ranking) or a handover that names its reason: unknown words, an exclusion, a comparison, a share, an average over time, no measure, or a dimension that cannot break a measure down
5. **Compile.** `planner/compiler.py` turns a plan into a sqlglot tree. With a handover, `nlp/retrieval.py` ranks the layer with BM25, the slice is closed over join paths, and `llm/prompt.py` shows a model only that slice, as the role may see it
6. **Guard.** `guardrails/guard.py` checks every statement the same way, then rewrites every table it reads to the role's visible columns and the principal's rows, and caps it
7. **Price.** `guardrails/cost.py` reads `EXPLAIN (FORMAT JSON)` estimates of the final statement and refuses one over the budget
8. **Execute.** `execution/executor.py` runs it on a worker thread, interrupts it at the timeout, and caches the result by its final SQL text
9. **Answer.** `respond.py` assembles the table, a chart suggestion, a headline and explanation in the question's language, lineage with owners and formulas, guardrail notices, the trace and the SQL as executed and as written

## Key decisions

### A governed semantic layer, not raw schema access

Measures are defined once in `semantic/metrics.yaml` with an owner: net revenue is gross sales minus returns, gross sales counts completed orders only, and returns count on their own business date. Bare "penjualan", "sales" and "omzet" mean net revenue, a documented choice of the finance owner. The planner compiles from these definitions, the prompt quotes them to a model, and the answer cites them, so "penjualan bersih" means one thing whoever asks.

### The planner answers only what it fully read

`planner/matcher.py` segments the question by dynamic programming: each position is either the start of a phrase in the vocabulary or a lone word, and the segmentation minimises unexplained words, then the number of segments. Any word left over hands the question to the model with a reason, and governed handover words (`kecuali`, `dibandingkan`, `kontribusi`, `rata-rata`) name the construct the planner does not compile. The first run of the held-out questions showed why segmentation matters: greedy longest-first matching read "jumlah unit diretur" as "jumlah unit" (units sold) plus a stray "diretur", where a filler plus "unit diretur" (returned units) explains every word.

### Measures meet only after aggregation

Joining sales lines to return lines before summing counts a sale once per matching return, and an inner join drops a branch with no returns. `planner/compiler.py` aggregates each fact on its own date column in its own CTE and joins the totals with a FULL OUTER JOIN, counting a missing side as zero; ratios divide by `NULLIF(..., 0)`. Joins walk many-to-one edges only (`semantic/layer.py`), so adding a dimension can never multiply a fact's rows. Member values and dates enter the tree as literals, never as text.

### Guardrails read the syntax tree

`guardrails/statement.py` parses in DuckDB's dialect and refuses anything but one SELECT or set operation, then walks the whole tree for writes, DDL, `PRAGMA`, `COPY`, `ATTACH`, `INSTALL`, `SET`, `SELECT ... INTO` and table functions such as `read_csv`, `query` and `range`, so a DELETE inside a CTE is found too. `guardrails/allowlist.py` allows only tables declared in the layer and functions on an allow-list; EXISTS is a predicate, not a call, so an anti-join written with NOT EXISTS runs. `guardrails/columns.py` resolves columns by qualifying the tree against the role's visible schema; a column that resolves only against the full catalogue is hidden from the role and refused by name, while one that resolves nowhere is a mistake reported with feedback.

Which names read a table and which read a CTE is decided once, in `guardrails/names.py`, the way DuckDB decides it: a name without a schema reads the CTE of that name visible where it stands, and anything else reads the catalogue. sqlglot's scope analysis answers this for every reference, with one correction measured against DuckDB: inside a recursive CTE, only the recursive term of a plain UNION sees the CTE itself, so the same name in the anchor, or under INTERSECT, EXCEPT or UNION BY NAME, reads a table. A name that no CTE in the statement carries is a table wherever it stands. The allow-list, the column checks, the join check and the rewrite all use this one answer. The names of the governed tables are reserved: a CTE, a subquery or an alias that takes one (`WITH orders AS ...`, `FROM returns AS orders`, `(SELECT ...) AS customers`), at any depth and in any case or quoting, is refused as `table_name_reused`, so a governed name always means the governed table. An alias that repeats its own table's name (`FROM orders AS orders`) names nothing new and passes. Because a refusal is final, the model's prompt asks it to give every CTE, subquery and alias a name of its own; the rule is enforced on the tree, not by the prompt. Names are compared after normalisation, and the SQL that runs is generated from the normalised tree, so quoting cannot make two names differ for DuckDB that are equal to the guardrails.

A check by name sees only named columns, and DuckDB can read a column without naming it: a table or alias used as a value is a struct of every physical column (`SELECT c FROM customers c`, `p['unit_cost']`, `(p).unit_cost`, `ARRAY_AGG(c)`), `#7` is a column position, `* LIKE 'credit%'` is a pattern the schema cannot expand, and `customers AS c(a, b, ...)` renames columns by position. `columns.py` refuses each of these as `column_not_named`. The struct reads passed the guardrails until an independent review found them; the fix added this rule, the relation rewrite below as a second line of defence, and eleven attack cases to `eval/guardrails.yaml`.

`guardrails/joins.py` refuses joins that link nothing (CROSS, comma, `ON 1 = 1`) unless one side is provably small from the query's shape, an aggregate without GROUP BY, a VALUES list or a LIMIT of a fixed row count within the bound, which is how the compiler's grand totals pass. A LATERAL subquery runs once per row on its left, so it counts as linked when one of its own conditions ties an outer column to one of its columns. A CTE on either side is judged by the CTE DuckDB reads there, never by another CTE of the same name elsewhere in the statement.

### Every table is rewritten to what the user may see

`guardrails/rls.py` replaces every reference to a base table, for every role and found as `names.py` resolves names, with a subquery under the same alias that projects only the role's visible columns the query uses. For a scoped principal, a protected table's subquery is also filtered to their branches. That covers CTEs, recursive CTEs, subqueries, unions and self-joins, keeps a LEFT JOIN a LEFT JOIN, and means an upper-case `ORDERS` or a schema-qualified `main.orders` cannot slip past. Order lines carry no branch, so their policy filters through their order: `order_id IN (SELECT order_id FROM main.orders WHERE branch_id IN (...))`. Every table the rewrite names is schema-qualified like this, and DuckDB resolves a schema-qualified name in the catalogue only, so no CTE or alias in the statement can stand in for an injected reference, even one the reserved-name check did not refuse. Because each relation holds only visible columns, a way of reading a column that the checks did not foresee still finds no hidden one. A TABLESAMPLE moves inside with its table, and a PIVOT is given every visible column, since it groups by all the columns it receives. Scope never appears in a prompt.

The rewrite first named the tables it injected without a schema. An independent review found that a CTE called `orders` then replaced the orders table inside the order-lines filter, so a branch manager's own CTE decided which order lines they saw: one listing every order id returned every branch's lines. Probing the same class found two more gaps. DuckDB reads a recursive CTE's anchor from the table of the same name, which scope analysis took for the CTE, so `WITH RECURSIVE orders(k) AS (SELECT 1 FROM orders UNION ALL ...)` counted every branch's orders unfiltered, and the same shape read `customers.credit_limit`, a column hidden from every role. The join check also looked CTEs up by name across the whole statement. The fix has three layers: governed names are reserved, so such a CTE is refused; every injected reference is schema-qualified, so a CTE the check missed still could not capture one; and names resolve as DuckDB resolves them, which closes the recursive anchor and the join lookup. It added twelve attack cases to `eval/guardrails.yaml`, and `copilot/tests/test_table_names.py` runs each shape against the rows a branch manager may see.

### Cost and time are checked separately from rows

The mandatory LIMIT (500 rows) protects the browser, not the warehouse. A LIMIT that is not a fixed row count (a percentage, WITH TIES or a subquery) is replaced by the cap, so the SQL shown as executed always carries one. `guardrails/cost.py` prices the final, rewritten statement from the largest estimated cardinality in DuckDB's plan, never EXPLAIN ANALYZE, and refuses one above 5,000,000 rows with a suggestion to narrow the period; a fan-out join on product id is estimated at about 54.6 million rows on the demo warehouse and refused. Estimates can be wrong, so `execution/executor.py` interrupts any statement still running after 5 seconds, since DuckDB has no statement timeout of its own.

### The database is locked down too

`execution/warehouse.py` opens the file read-only with external access disabled, extension autoload and install off, community extensions off, two threads, a 1 GB memory limit and the configuration locked. A read-only DuckDB connection can otherwise still read and write files, so the allow-lists are backed by the engine itself.

### Models see a slice, are corrected on errors only, and never receive rows

`llm/prompt.py` gives a model the rules, the tables and visible columns of the slice, the many-to-one joins between them, the governed measure definitions with filters and date columns, and a few member values. On a retry it receives only the previous SQL and the parser's or database's error text. A refusal is final (`errors.py` marks only syntax, unknown-reference and database errors as retryable), so a model cannot probe the rules. The explanation is written by code from the plan or the SQL's lineage, so result rows are never sent to a provider. Database error text can still quote a value from the user's own rows (a conversion error names the string it could not convert), which is why `docs/status.md` lists what would reach a provider as not yet reviewed.

### Deterministic adapters for tests and the demo

`llm/scripted.py` returns canned replies per normalised question and attempt. Tests script wrong replies to exercise the retry loop and the guardrails; the demo loads `demo/llm-script.yaml`, and the interface labels those answers as written by a scripted demo model. `llm/openai_compatible.py` works with any OpenAI-compatible endpoint through the standard library, with an injectable transport so its tests never open a connection.

### Evaluation by execution accuracy, with traps

`evaluation/compare.py` counts a case correct when the candidate's rows equal the gold rows as a multiset (or in order when the question asks for one), under any ordering of columns, with a 0.01 tolerance. Execution accuracy can accept a wrong query that matches by luck on one database, so the seed plants traps (`warehouse/retail_warehouse/orders.py`): a branch with sales but no returns, returns that land in the month after the sale, cancelled orders, and app orders just after local midnight on the first of the month in all three time zones, which are still the previous day in UTC. Row-scope cases are a hard gate reported apart from the score. Gold SQL is hand-written in a different style from the compiler, and the published report is rerun by the test suite.

### Business dates are local

`order_date` and `return_date` are the branch's local business date in WIB, WITA or WIT; `ordered_at` is the UTC instant. The layer dates every measure by its business date, and the prompt tells a model never to derive dates from `ordered_at`, so "bulan lalu" means the same calendar days in Medan and Jayapura.

## Request, error and logging contracts

- `GET /health` returns status, service, the product version from the root `package.json`, the as-of date, the last day with data and the model in use
- Expected failures are typed (`sql_copilot.errors`, `copilot_api.errors`) and become `{"error": {"code", "message", "details", "request_id"}}` once, in `api/copilot_api/errors.py`. Refusals are 403, questions the planner cannot compile and statements that fail are 422, timeouts 504, an unavailable model 503. Details carry guardrail rules, the refused SQL, attempt codes and, for model SQL, the handover reason and the slice; never database or provider text
- Every request gets an `X-Request-ID`; log lines are JSON with the version and the request id, secrets and personal data are redacted, and questions are logged by fingerprint
- `X-Persona` selects a demo persona. In production the role and branch scope would come from the identity provider's claims; the persona header is the stand-in

## Web application

The workspace (`web/src/pages/workspace/`) keeps the question in the URL, re-asks when the persona changes, and shows the answer beside its SQL: as executed, with lines the guardrails added highlighted, as written, and in an editor that can check or run edited SQL through the same pipeline. The semantic model page draws the ERD from `/api/semantic/erd` with a layered layout (`pages/model/_utils/erd-layout.ts`). Charts are plain SVG laid out at the container's measured width, so they stay legible from 390 px phones to 1440 px desktops.
