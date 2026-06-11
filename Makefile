.PHONY: help dev test test-e2e lint lint-fix clean kill

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

dev: ## Start backend + frontend (one command)
	@npm run dev:full

test: ## Run all unit tests (backend + frontend)
	@echo "=== Backend tests ==="
	@backend/.venv/bin/python -m pytest backend/tests/ -v --ignore=backend/tests/test_e2e.py
	@echo ""
	@echo "=== Frontend tests ==="
	@npm test

test-e2e: ## Run E2E tests (real Google Sheets + Telegram)
	@backend/.venv/bin/python -m pytest backend/tests/test_e2e.py -v -s

test-all: ## Run ALL tests (unit + e2e)
	@backend/.venv/bin/python -m pytest backend/tests/ -v -s
	@npm test

lint: ## Run linters (Python + JS)
	@backend/.venv/bin/ruff check backend/
	@npm run lint

lint-fix: ## Auto-fix lint issues
	@backend/.venv/bin/ruff check backend/ --fix
	@npm run lint:fix

clean: ## Kill all running servers
	@pkill -f "uvicorn backend.app.main:app" 2>/dev/null || true
	@pkill -f "vite" 2>/dev/null || true
	@echo "Servers stopped"

kill: ## Force kill ports 8000 and 5173
	@lsof -ti:8000 | xargs kill -9 2>/dev/null || true
	@lsof -ti:5173 | xargs kill -9 2>/dev/null || true
	@echo "Ports freed"
