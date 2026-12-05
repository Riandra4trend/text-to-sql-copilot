# Text-to-SQL Copilot

Governed answers to business questions, with the SQL behind every number.

![Answer workspace: net revenue by branch last month, with the compiled SQL](docs/screenshots/01-answer-workspace.png)

## The problem

Business users at a retail and distribution company ask questions such as "Berapa penjualan bersih per cabang bulan lalu?" (net revenue per branch last month) and wait days for an analyst. Letting a language model write SQL directly is risky: it can join sales lines to returns and double count, redefine "net revenue" each time, show a branch manager other branches' rows, read columns nobody should see, or scan the whole warehouse.

## What the prototype does

- **Answers from a governed semantic layer.** Measures, dimensions, joins, time grains, Indonesian and English synonyms, owners and access rules live in version-controlled YAML (`semantic/`). Net revenue is gross sales minus returns, each on its own business date, for every user
- **Compiles common questions without any model.** A rule-based planner reads the question (abbreviations, Indonesian suffixes, relative and explicit periods, members such as "Cabang Bandung" or "Horeka", rankings such as "5 besar") and compiles SQL from the definitions. It answers only when every word is explained; otherwise it hands over with a reason
- **Uses a model only with a slice of the schema.** BM25 retrieves the measures, dimensions and tables a question needs; a language model sees only that slice as the user's role may see it, gets up to two corrections for syntax and database errors, and never receives result rows; on a retry it gets only the parser's or database's error text
- **Guards every statement on its syntax tree.** One SELECT; no writes, file access or settings anywhere in the tree; allow-listed tables, columns and functions per role; no CTE, subquery or alias named after a governed table; every column read by name, so a whole row, a column position or a column pattern is refused; no joins that link nothing; every table rewritten into a subquery holding only the role's visible columns and, for a branch manager, only their branch's rows; a mandatory LIMIT; a cost check through EXPLAIN; a timeout. Refusals are final
- **Shows its work.** Every answer has a table, a chart suggestion, a plain explanation in the question's language, the SQL as executed (with the guardrails' additions highlighted) and as written, the definitions and owners behind it, and the pipeline trace
- **Measures itself.** 66 synthetic questions with hand-written gold SQL and 43 guardrail attack cases, scored by execution accuracy, with a hard gate on row scope

| | |
| --- | --- |
| ![Row-level security for a regional manager](docs/screenshots/02-row-level-security.png) | ![A model-written query refused for reading a hidden column](docs/screenshots/03-guardrail-refusal.png) |
| ![The semantic model as an ERD](docs/screenshots/04-semantic-model-erd.png) | ![The evaluation report](docs/screenshots/05-evaluation-report.png) |

## Architecture

```
web/ (React, Vite)  --HTTP-->  api/ (FastAPI)  -->  copilot/ (engine)  --read-only-->  DuckDB warehouse
                                                       |
                     semantic/*.yaml ------------------+  planner -> compiler
                     demo/llm-script.yaml (or a model) +  retrieval -> model adapter
                                                       +  guardrails -> cost guard -> executor -> answer
```

`docs/architecture.md` describes the components, the flow of a question and the decisions behind them; `docs/design-system.md` the interface.

## Run it on Windows

Requirements: Node 24, npm 11, uv 0.12 (Python 3.12 is installed by uv from `.python-version`). `make` targets exist for every command, and each one delegates to the npm script of the same name, so without make use npm directly.

```powershell
npm run setup        # uv sync (Python 3.12 workspace) and npm install for the web app
npm run seed         # build the synthetic warehouse in data/warehouse.duckdb (about 7 s)
npm run build        # build the web app into web/dist
npm run api          # serve the API and the web app on http://127.0.0.1:8000
```

Open http://127.0.0.1:8000, pick a persona under "View as" (head-office analyst, branch managers in Bandung and Makassar, the regional manager East) and try the example questions. For development, `npm run web` serves the app with hot reload on http://127.0.0.1:5173 and proxies `/api` to the API.

From the terminal:

```powershell
npm run ask -- "Berapa penjualan bersih per cabang bulan lalu?"
uv run copilot-ask --persona manajer-bandung "Tren penjualan bersih per bulan tahun ini"
uv run copilot-ask --sql "SELECT credit_limit FROM customers"
```

No key is needed: questions the planner hands over are answered by a scripted demo model for the demo questions, and explained otherwise. To use a real model, copy `.env.example` to `.env` and set `LLM_PROVIDER=openai_compatible` with `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY`; never commit the key.

## Test it

```powershell
npm run test         # pytest (warehouse, engine, API) and Vitest; tests build their own warehouse
npm run check        # Ruff, Biome, mypy strict and the TypeScript check
npm run build        # production build of the web app
npm run ci           # all of the above, as CI runs it
npm run eval         # evaluation, planner only, into data/eval-planner.json
npm run screenshots  # capture docs/screenshots from a running API with Chrome
```

Tests run offline with no Docker, GPU or API key. `npm run eval:llm` evaluates a configured model and is never part of CI. `npm run compose:check` validates the Docker setup without starting it.

## Status

A working prototype on synthetic data: warehouse, semantic layer, planner and compiler, guardrails, execution, model adapters, evaluation, API and workspace are built and tested (377 Python and 50 web tests). On 65 answerable synthetic questions the planner compiled 59 without a model and all 59 matched the gold rows; the other 6 are handed over by design, every row-scope case passed and all 43 guardrail attacks were refused with the expected rule. The 56 development questions shaped the planner's vocabulary, so their score is optimistic. Ten held-out questions compiled 8 of 10 on their first run, all correct; after a matcher fix all 10 pass, so that set is no longer unseen. These are synthetic results, not a measure of performance on a client's questions. No real model, warehouse, identity provider or user has been involved; `docs/status.md` lists what is and is not validated.

## Repository map

| Path | What |
| --- | --- |
| `semantic/` | The semantic layer in YAML |
| `warehouse/` | The synthetic warehouse seed |
| `copilot/` | The engine and its tests |
| `api/` | The FastAPI service and its tests |
| `web/` | The analytics workspace |
| `eval/` | Gold questions and guardrail cases |
| `demo/` | Demo personas, example questions and scripted model replies |
| `docs/` | Architecture, design system, status, conventions, results and screenshots |

Everything in the warehouse, fixtures and demo is fictional: branches are cities with a generic "Cabang" prefix, products have no brands, customers are codes, personas are job titles, and no real company is presented as a customer.
