# Demo targets — included automatically by the root Makefile via
# `-include scripts/demo/*.mk`. Keep recipes indented with a real tab.

.PHONY: demo-reset demo-up demo-down demo-preflight

demo-reset: ## Wipe SQLite, migrate, and seed demo data
	@bash scripts/demo/reset.sh

demo-up: ## Start backend, parent-web, and static demo server
	@bash scripts/demo/up.sh

demo-down: ## Stop all processes started by demo-up
	@bash scripts/demo/down.sh

demo-preflight: ## Validate the seven demo subsystems
	@bash scripts/demo/preflight.sh
