# Status

Version 0.1.0, prototype. Everything below runs on a synthetic warehouse of a fictional distributor. Nothing has been connected to a client's warehouse, identity provider or users, and no real language model has been evaluated.

## Implemented

- Synthetic warehouse in DuckDB (`warehouse/`): 12 branches in Indonesian cities on WIB, WITA and WIT time, 35 generic products in 8 categories with a 4 percent price rise in April 2026, 900 pseudonymous trade customers in 4 segments, 52,468 orders (2,047 cancelled), 191,346 order lines and 9,988 returns from 1 January 2025 to 13 October 2026, deterministic for a seed; Lebaran, weekday and December seasonality; planted traps for evaluation; built in about 7 seconds
- Semantic layer in YAML (`semantic/`): 6 entities with their visible columns, 9 many-to-one joins, 11 measures with owners and Indonesian and English definitions and synonyms, 9 dimensions with members and member synonyms, 5 time grains, 14 relative periods, month and quarter vocabulary, 3 roles, 5 row policies and the guardrail limits; validated for cross references at load and against the warehouse catalogue at start-up
- Question normalisation with Indonesian abbreviations and suffixes and language detection; explicit periods (dates, months, quarters, years, ranges) and relative periods resolved against the as-of date; phrase segmentation by dynamic programming; plans with measures, dimensions, grain, period, member filters and ranking (including "terlaris" and "5 besar"); handovers with a named reason
- SQL compiler from plans: drill-across with one CTE per fact on its own date column and a FULL OUTER JOIN of totals, ratios with `NULLIF`, many-to-one join paths only, literals for member values and dates, ordering and limits for rankings
- BM25 retrieval over the layer (names, labels, synonyms; bigrams; fillers dropped; relative cut-off) and a schema slice closed over join paths, filtered by role
- Guardrails on the sqlglot tree: one statement; a query at the root; no write, DDL, `PRAGMA`, `COPY`, `ATTACH`, `INSTALL`, `SET`, `SELECT INTO` or table function anywhere in the tree; allow-listed tables and functions, with EXISTS treated as a predicate; columns resolved per role, with hidden and unknown columns told apart; every column read by name, so whole-row and struct reads, column positions, star patterns and positional column aliases are refused; no join that links nothing unless one side is provably small, with a correlated LATERAL counted as linked; every base-table reference rewritten, for every role, into a subquery of the role's visible columns the query uses, filtered to the user's branches where a row policy applies; a mandatory LIMIT of 500 that also replaces percentage and WITH TIES limits; a cost guard on `EXPLAIN (FORMAT JSON)` estimates with a 5,000,000-row budget
- Execution on a hardened read-only DuckDB connection (external access, extension loading and configuration changes off) with a 5-second interrupt, typed JSON-ready rows, truncation flag and an LRU result cache keyed by the final SQL
- Model path: an adapter protocol, prompts with the role-visible slice, governed definitions and member values, SQL extraction, up to two corrections for syntax, unknown-reference and database errors only, final refusals; a scripted adapter for tests and the demo, and an OpenAI-compatible adapter on the standard library
- Answers: typed columns with measure formats, rule-based chart suggestion (KPI, bar, line or table), headlines and explanations written by code in the question's language, lineage with formulas and owners, guardrail notices, the pipeline trace with timings and BM25 scores, SQL as executed and as written
- Evaluation: 66 questions with hand-written gold SQL (10 held out), 31 guardrail attack cases, execution accuracy by multiset comparison with column permutation and tolerance, a hard row-scope gate, a JSON report and a command line; the model path runs only with `--llm` and a configured key
- API: ask, run and check SQL, personas, recent questions, examples, the semantic model and ERD, the guardrail policy, the evaluation report, health with the version, the error envelope with request ids, and the built web app
- Web workspace in Indonesian and English: question box with examples, answer with chart and table, explanation, highlighted SQL as executed (with guardrail additions marked) and as written, an editor that checks or runs SQL as the selected persona, guardrail notices, model attempts, lineage and trace; a refusal story; the semantic model with its ERD and glossaries; the guardrail policy with live checks; the evaluation report; loading, empty, error and not-found states; layouts from 390 px to 1440 px
- Command lines: `copilot-seed`, `copilot-ask` and `copilot-eval`

## Evaluation results

Published in `docs/results/eval-planner.json` (`npm run eval:publish`), planner only, no model, on the demo warehouse (seed 2026, as of 14 October 2026). These numbers come from synthetic questions written by the developer against synthetic data; they show the mechanism works, not how it performs on a client's questions.

| Measure | Result |
| --- | --- |
| Questions | 66: 65 answerable and 1 that must be refused |
| Planner coverage (compiled without a model) | 59 of 65 (90.8 percent) |
| Accuracy when compiled (rows equal to gold) | 59 of 59 |
| Accuracy over all answerable questions | 59 of 65 (90.8 percent); the 6 misses are the "beyond the planner" cases, handed over by design |
| Row-scope gate | Passed: 4 scoped cases correct, and a branch manager's gross-profit question refused |
| Guardrail cases refused with the expected rule | 31 of 31 |

The 56 development questions were used to tune the vocabulary, so their score is optimistic by construction. The 10 held-out questions (`h01` to `h10`) were written after the vocabulary was frozen. Their first and only run before any change compiled 8 of 10, all 8 correct (`docs/results/eval-heldout-first-run.json`); both misses came from greedy phrase matching, which was then replaced by the segmentation in `planner/matcher.py`, after which all 10 compile and match. That fix is an engine change, not new vocabulary, but the held-out set is no longer unseen.

Guardrail cases `g21` to `g31` were added after an independent review found that a table or alias read as a value (DuckDB's whole-row struct, as in `SELECT c FROM customers c` or `p['unit_cost']`) passed the column allow-list and returned hidden columns such as credit limits and product costs, for the analyst and a branch manager alike; row filtering was not affected. The 20 earlier cases did not test this, so 20 of 20 was not evidence that hidden columns could not be read. The fix refuses every read of a column that does not name it and rewrites every table to hold only the role's visible columns.

Questions the planner hands over by design: comparisons between periods, exclusions, averages of daily totals, anti-joins ("customers who have not ordered since July") and shares of a total.

## Tested, and how

| Area | Tests | What they check |
| --- | --- | --- |
| Warehouse | 13 in `warehouse/tests/test_seed.py` | Same seed gives the same data; another seed differs; atomic rebuild; line amounts; every foreign key; returns after their sale and within their line; Jayapura with sales and no returns; returns in the next month; midnight orders on the previous UTC day in all three time zones; cancellation rate; metadata; pseudonymous codes and reserved e-mail domain |
| Semantic layer | 16 in `test_semantic.py` | Load; broken formula, column, reference, dimension and role reported by name; a primary key hidden from a role; misspelt fields; many-to-one join paths; base measures; role visibility; catalogue check both ways; members and synonyms; unique product short names; the ERD |
| Language | 13 in `test_language.py`, 26 in `test_periods.py` | Tokens, abbreviations, suffixes, language detection; BM25 against a hand-computed score; ranking; slice closure; hidden measures; 13 relative periods against the as-of date; explicit months, days, ISO dates, quarters, years and ranges |
| Planner | 27 in `test_planner.py` | The hero question; Indonesian and English reach the same plan; measures, dimensions and grains; filter labels; multi-member filters; rankings; best-selling; 8 handover reasons; segmentation versus greedy matching; qualifiers; matched terms |
| Compiler | 16 in `test_compiler.py` | Drill-across shape; a branch without returns kept and its net equal to gross; a naive join shown to drop it; NULLIF ratios; bounded totals pass the guardrails; escaped literals; grains on each fact's own date; ranking; one join per table; every measure compiles and runs |
| Guardrails | 65 in `test_guardrails.py` | DELETE, DROP, UPDATE, INSERT, CREATE, PRAGMA, ATTACH, COPY, SET and INSTALL refused; multiple statements; DELETE in a CTE, SELECT INTO, read_csv, query and range; tables outside the layer; non-allow-listed columns (credit limit, manager e-mail, product cost, through a CTE); role-hidden cost; columns read without their names (a whole row, `ARRAY_AGG` of a row, a struct field by bracket or dot, a correlated row, ORDER BY a row, `#7`, `* LIKE`, positional column aliases) refused for the analyst and a branch manager; star expansion; unknown columns and syntax errors retryable with feedback; refusals final; functions; joins that link nothing; bounded cross join; a percentage LIMIT does not bound a join; NOT EXISTS runs and matches a LEFT JOIN formulation; tables inside EXISTS scoped; a correlated LATERAL linked and scoped, and one that links nothing refused; case-insensitive names; lineage |
| LIMIT and the relation rewrite | 23 in `test_limit_and_rls.py` | LIMIT added, lowered, kept, replaced when not literal, when a percentage or WITH TIES, on a union and as FETCH; analyst queries projected but not filtered; every table holds only the visible columns the query uses, for every role; a whole-row read that slipped past the checks still finds no hidden column; same-alias subquery; self-joins, subqueries and unions all rewritten; a CTE reusing a table name; LEFT JOIN kept; order lines through their order; regional scope; home-branch customers; empty scope; unprotected tables; minimal projection; PIVOT and TABLESAMPLE under row scope |
| Execution | 17 in `test_execution.py` | Plan peak rows; a fan-out join priced and refused; a normal query within budget; a slow query interrupted at the timeout; database errors retryable with text kept for the model only; typed rows; truncation; cache hits, eviction and scope separation; column kinds |
| Model adapters | 12 in `test_llm.py` | The prompt holds only the slice; hidden columns never reach the model; governed definitions and business dates; retries carry only SQL and error; SQL extraction; scripted replies; the demo script; the OpenAI-compatible request; provider failures and empty replies |
| Pipeline | 13 in `test_pipeline.py` | Planner answers with lineage, notices and trace; branch scope; English explanation; hidden measures refused before SQL; handover explained without a model; one correction of an unknown column; refusals not retried and carrying the handover and slice; three failures exhausted; model SQL scoped; empty results answered; user SQL guarded; check without running; trend headline skips the unfinished month |
| Answers | 16 in `test_answer.py` | Rupiah, percentages, counts and buckets in both languages; chart suggestions; leader and lowest headlines; trend headline over the last full bucket; empty results |
| Evaluation | 12 in `test_compare.py`, 6 in `test_evaluation.py` | Multiset and ordered comparison, column permutation, tolerance, dates, duplicates, nulls, extra columns; summary arithmetic; the scope gate; case outcomes; guardrail cases pass only on the expected rule; the dataset; the published report reruns from the code |
| Command lines, logs, repository text | 4 in `test_cli.py`, 6 in `test_logs_and_version.py`, 3 in `test_repository_text.py` | Ask and refusals as JSON; the evaluation command; `--llm` without a key; JSON log lines with version and request id; redaction; question fingerprints; the version source; no em or en dash, written, escaped or as a lookalike glyph; Markdown list punctuation |
| API | 16 in `api/tests/test_api.py` | Health; a full answer and the request id; persona scope; the refusal envelope; forbidden measure; handover reason; validation errors; unknown persona; check without running; run in Indonesian; history; read-only views; missing report; an unexpected failure that hides its text; the model path; serving the web build |
| Web | 50 in `web/src/**/*.test.ts(x)` | 22 contrast pairs and the token file; Rupiah and date formats; SQL tokenizer and injected-line marking; scales; error envelope parsing and the refusal story; logger redaction; ERD layering and layout; chart data; SQL view, refusal card in both languages, check result, example chips and the answer layout |

Latest local run (2026-10-14, Windows 11, Python 3.12.15, Node 24.19): 304 Python tests passed (`npm run test:py`: 13 warehouse, 275 engine, 16 API), 50 web tests passed (`npm run test:web`), Ruff and Biome clean, mypy strict clean on 91 files, TypeScript clean, production build passed, `docker compose config` valid.

## Not validated

- A client's warehouse, schema or questions: everything runs on synthetic data shaped by the developer, so coverage and accuracy on real questions are unknown
- A real language model: the model path is exercised only with scripted replies; `npm run eval:llm` exists but has not been run, and no claim is made about a model's accuracy
- Real users: no analyst, manager or business user has used the workspace
- Identity: personas stand in for an identity provider; there is no login, session or token validation
- Production: no deployment, persistence of history, audit trail, load test, penetration test or security review; the Docker files are validated with `docker compose config` only
- Cost budgets and timeouts on a large warehouse: the 5,000,000-row budget and 5-second timeout fit the demo's 191,346 lines, not a client's volume
- Data protection review of what would reach a model provider (questions, schema metadata, error text) under Indonesia's personal data protection law

## Known limits

- The planner compiles single-period metric questions; comparisons, exclusions, shares, averages over time and anti-joins go to the model
- Members must be named as in the data or a governed synonym; spelling mistakes are not corrected
- Language detection uses governed marker words; mixed-language questions follow whichever language has more markers
- The cost guard trusts DuckDB's estimates, which can be far off; the timeout is the backstop
- The function allow-list is built from sqlglot's names and may refuse a harmless function it does not list
- Columns must be named one by one: whole-row reads, column positions and star patterns such as `* LIKE` are refused even when they would read only visible columns
- Every table becomes a subquery in the SQL shown as executed, so that SQL is longer than the SQL as written
- The result cache lives in memory and is cleared on restart; history is in memory and per process
- Returns are booked against the branch that sold the goods; the warehouse has no transfers between branches
- Explanations for model-written and user SQL describe tables and scope, not measures, because that SQL was not compiled from definitions
