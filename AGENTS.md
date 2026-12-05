# Text-to-SQL Copilot

Business users ask questions in Indonesian or English ("Berapa penjualan bersih per cabang bulan lalu?") and get an answer from a governed semantic layer, with the SQL behind it. A rule-based planner compiles common metric questions from the YAML definitions without any model; other questions go to a language model that sees only the slice of the schema they need. Every statement, whoever wrote it, passes the same guardrails on the sqlglot syntax tree: one SELECT, allow-listed tables, columns and functions, every column read by name, no unbounded cross joins, every table rewritten to hold only the role's visible columns and the user's rows, a mandatory LIMIT, and a cost check through EXPLAIN. It is a prototype on a synthetic retail and distribution warehouse in DuckDB; `docs/status.md` says what is and is not validated.

| Path | What | Stack |
| --- | --- | --- |
| `semantic/` | The semantic layer: entities and columns, measures with owners, dimensions, time grains and periods, roles and row policies, language rules | YAML |
| `warehouse/retail_warehouse/` | Deterministic synthetic warehouse: 12 branches on WIB, WITA and WIT, products, pseudonymous customers, orders, lines and returns, with planted evaluation traps | Python 3.12, DuckDB |
| `copilot/sql_copilot/` | Engine: `semantic/` loader and catalogue, `nlp/` normalisation and BM25 retrieval, `planner/` matcher, periods, plans and compiler, `guardrails/`, `execution/`, `llm/` adapters, `answer/`, `evaluation/`, and the pipeline | Python 3.12, sqlglot, DuckDB, Pydantic |
| `api/copilot_api/` | HTTP API: ask, run and check SQL, personas, history, semantic model and ERD, guardrail policy, evaluation report; serves the built web app | FastAPI, Uvicorn |
| `web/` | Analytics workspace: question box, answer with chart and table, editable highlighted SQL, lineage, guardrail notices, ERD, guardrails and evaluation pages | React 19, TypeScript, Vite, TanStack Query, react-router, ts-pattern, ts-belt, Vitest, Biome |
| `eval/` | Gold questions with hand-written SQL, and guardrail attack cases | YAML |
| `demo/` | Demo personas (job titles, branch scopes), example questions, scripted demo-model replies | YAML |
| `docs/` | Architecture, design system, status, conventions, published evaluation results, screenshots | Markdown, JSON, PNG |

## Read this before you write

| Before | Read |
| --- | --- |
| Any `.ts` or `.tsx`, including a one-line change | `docs/conventions/typescript.md`, the standard's full ruleset adapted to this workspace |
| A change to `semantic/*.yaml` | `docs/architecture.md` (semantic layer); then run `npm run test:py` and `npm run eval`. A definition change that moves results needs `npm run eval:publish` and an updated `docs/status.md` |
| A change to the guardrails or the row policies | `copilot/sql_copilot/guardrails/` module docstrings and `copilot/tests/test_guardrails.py`, `test_limit_and_rls.py`, `test_table_names.py`; every refusal must stay final, every table reference must stay rewritten, and every new way of reading a column needs a test and a case in `eval/guardrails.yaml` |
| A change to the planner or the compiler | `copilot/tests/test_planner.py`, `test_compiler.py` and the evaluation; never tune vocabulary against the held-out cases (`h01` to `h10`) |
| An endpoint or an error code | `api/copilot_api/errors.py`, `api/copilot_api/messages.py` and `copilot/sql_copilot/messages.py` |
| Colours, type, spacing or a new component | `docs/design-system.md` and `web/src/styles/tokens.css` |

## TypeScript rules (from the standard)

- Components are `const X: FC<TProps> = (props): ReactElement =>`, props read as `props.x`, never destructured in the parameter list
- Arrow functions only; every function declares its return type
- No plain strings: user-facing copy lives in `web/src/messages/<feature>/message.ts` as `SCREAMING_SNAKE` objects with an `en` and an `id` half; domain keys, API paths, routes and query keys live in `web/src/shared/`
- `T` prefix for types, `I` for interfaces, `E` for enums and error classes (`EApiError`)
- `ts-pattern` instead of `if`/`else` chains, `switch` and nested ternaries; `@mobily/ts-belt` (`A`, `D`) instead of native array and object methods
- Files stay under 200 lines; logic lives in `_hooks/` and `_utils/`, components render; page hooks return a `VIEW` union rendered with `match`
- No comments in TypeScript; Biome formats and lints (`npm run lint:web`); log through `web/src/lib/logger.ts`, never `console` directly

## Python rules

- Type hints everywhere (`mypy --strict` passes), Pydantic at boundaries, small modules, `ruff` clean
- No `print` in application code: log through `sql_copilot.logs` with values in `extra=` fields; command lines write their output with `sys.stdout.write`
- User-facing copy lives in `copilot/sql_copilot/messages.py` and `api/copilot_api/messages.py`
- Expected failures are typed errors (`sql_copilot.errors`, `copilot_api.errors`), mapped once at the HTTP boundary to `{"error": {"code", "message", "details", "request_id"}}`; a client never receives exception text, database errors or provider responses

## Engine rules

- One pipeline for every author of SQL: planner, model and user statements all pass `Guardrails.check`, the cost guard and the timed executor
- Row-level security is a syntax-tree rewrite, never a prompt instruction; a model never receives result rows, and on a retry it receives only parser or database error text
- A guardrail refusal is final and is not retried; only syntax, unknown-reference and database errors are sent back to the model, at most `max_retries` times
- The planner answers only when every word is explained; a leftover word hands the question over with a reason instead of guessing
- External providers sit behind `sql_copilot.llm.adapter.LlmAdapter`; tests and the demo use the deterministic scripted adapter, and nothing in CI calls a network

## Logging and version

- One JSON object per line with `ts`, `level`, `service`, `version`, `env`, `logger`, `msg` and the request id; secrets and personal data are redacted, and questions and SQL are logged by fingerprint, never verbatim (`copilot/sql_copilot/logs.py`, `web/src/lib/logger.ts`)
- The root `package.json` holds the single product version; Python reads it through `sql_copilot.version`, the web build through Vite's `define`, and both the API and the web dev server serve it at `GET /health`
- Every change bumps that version in the same commit: patch for a fix, chore or docs change, minor for a feature, major for a breaking change

## Data must be synthetic and labelled

Every branch, product, customer code, persona and e-mail address in the warehouse, fixtures and demo is fictional: branches are Indonesian cities with a generic "Cabang" prefix, products are generic goods without brands, customers are codes such as `PLG-BDG-0042`, personas are job titles, and e-mail addresses use the reserved `example.invalid` domain. No real company is presented as a customer, and every number on screen comes from the synthetic warehouse.

## No em dashes

The em dash (U+2014) and the en dash (U+2013) are not used anywhere in this repository, written as characters or as escapes: not in code, comments, docs, UI copy, test names or fixtures. Rewrite the sentence with a comma, a colon, a semicolon, parentheses or a full stop. `copilot/tests/test_repository_text.py` enforces it.

## List items do not end with a full stop

A bullet or numbered item carries no closing full stop, even when it is a full sentence. The same test enforces it for Markdown.

## Commands

Every command is reachable through `make` (`make help`), and each target delegates to the npm script of the same purpose in the root `package.json`, so on Windows without make use `npm run <name>`: `setup`, `seed`, `test`, `lint`, `typecheck`, `check`, `build`, `ci`, `eval`, `eval:publish`, `eval:llm`, `ask`, `api`, `web`, `screenshots`, `compose:check`. Tests build their own warehouse and run offline once dependencies are installed, with no Docker, GPU or API key.

## Commits and pull requests

Branch off `main`, keep the branch short-lived, and squash-merge once CI is green. Fill `.github/PULL_REQUEST_TEMPLATE.md` section by section and review with `.github/PULL_REQUEST_REVIEW_TEMPLATE.md`. Commits are authored by the account that owns the work, and commits and pull requests carry no AI attribution of any kind.

## Where these rules live

This file is the single source of truth for agent instructions and is vendor-neutral. `CLAUDE.md` is a one-line stub that imports it (`@AGENTS.md`). Edit this file, never the stub.
