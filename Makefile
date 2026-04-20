.DEFAULT_GOAL := help
PYTHON ?= python3

-include scripts/demo/*.mk

.PHONY: help install backend desktop-shell agent web extension native native-test native-lint run-backend run-web run-desktop-shell test lint clean fetch-models

help: ## List all targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

install: backend agent desktop-shell web extension native ## Install all components

backend: ## Install backend (FastAPI)
	cd backend && $(PYTHON) -m pip install -e ".[dev]"

desktop-shell: ## Install Tauri desktop shell frontend dependencies
	cd native/apps/desktop-shell && npm ci

agent: ## Install local agent
	cd local-agent && $(PYTHON) -m pip install -e ".[dev]"

web: ## Install parent web dashboard
	cd parent-web && npm ci

extension: ## Install Chromebook student extension
	cd student-extension && npm ci

native: ## Verify native Rust workspace toolchain and dependencies
	cd native && cargo fetch

run-backend: ## Start FastAPI server
	cd backend && uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

run-web: ## Start Next.js dev server
	cd parent-web && npm run dev

run-desktop-shell: ## Start the Tauri desktop shell in development mode
	cd native/apps/desktop-shell && npm run tauri:dev

test: ## Run Python tests and web production validation
	cd backend && $(PYTHON) -m pytest
	cd local-agent && $(PYTHON) -m pytest
	cd parent-web && npm test
	cd student-extension && npm run build
	cd native && cargo test
	cd native/apps/desktop-shell && npm run check

lint: ## Run linters
	cd backend && $(PYTHON) -m ruff check .
	cd local-agent && $(PYTHON) -m ruff check .
	cd parent-web && npm run lint
	cd student-extension && npm run lint
	cd native && cargo fmt --check
	cd native/apps/desktop-shell && npm run lint

native-test: ## Run Rust workspace tests
	cd native && cargo test

native-lint: ## Run Rust workspace formatting checks
	cd native && cargo fmt --check

fetch-models: ## Download Layer 5 ONNX models (bge-reranker-v2-m3, bge-small-en-v1.5) into backend/models/
	bash scripts/fetch_models.sh

clean: ## Clean build artifacts
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name dist -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name build -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name node_modules -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .next -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .output -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .wxt -exec rm -rf {} + 2>/dev/null || true
	rm -f *.db
