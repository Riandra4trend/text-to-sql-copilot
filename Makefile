# Developer shortcuts. GNU make from the repository root (Git Bash on Windows). `make help` lists every target.
# Every target delegates to the npm script of the same purpose in the root package.json, so on a machine
# without make, `npm run <name>` is the equivalent (`make check` is `npm run check`).

.PHONY: help version setup seed test test-py test-web lint lint-py lint-web format typecheck check build ci \
	eval eval-publish eval-llm ask api web screenshots compose-check

help: ## List the available targets
	@grep -E '^[a-zA-Z0-9_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-16s %s\n", $$1, $$2}'

version: ## Print the product version (root package.json)
	@npm run --silent version

setup: ## Install the Python workspace (uv, Python 3.12) and the web app
	npm run setup

seed: ## Build the synthetic warehouse in data/warehouse.duckdb (about 7 s)
	npm run seed

test: ## Every test suite: Python (warehouse, engine, API) then the web app
	npm run test

test-py: ## Python tests (pytest)
	npm run test:py

test-web: ## Web unit tests (Vitest, two workers)
	npm run test:web

lint: ## Ruff and Biome
	npm run lint

lint-py: ## Ruff check and format check
	npm run lint:py

lint-web: ## Biome check of the web app
	npm run lint:web

format: ## Apply Ruff and Biome formatting
	npm run format

typecheck: ## mypy strict and the TypeScript check
	npm run typecheck

check: ## Lint and typecheck, as the pre-push check
	npm run check

build: ## Production build of the web app (web/dist, served by the API)
	npm run build

ci: ## What CI runs: check, every test suite and the build
	npm run ci

eval: ## Run the evaluation (planner only) into data/eval-planner.json
	npm run eval

eval-publish: ## Regenerate the published report in docs/results/eval-planner.json
	npm run eval:publish

eval-llm: ## Evaluate with the configured model (needs LLM_* settings and a key; never in CI)
	npm run eval:llm

ask: ## Ask one question from the terminal, for example: make ask Q="omzet bulan lalu"
	npm run ask -- "$(Q)"

api: ## Run the API on http://127.0.0.1:8000 (serves web/dist when built)
	npm run api

web: ## Run the Vite dev server on http://127.0.0.1:5173 (proxies /api to the API)
	npm run web

screenshots: ## Capture docs/screenshots from a running API with Chrome
	npm run screenshots

compose-check: ## Validate docker-compose.yml without starting anything
	npm run compose:check
