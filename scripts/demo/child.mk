# scripts/demo/child.mk
#
# Targets for driving the scripted Playwright child session.
# Include this fragment from the root Makefile with `include scripts/demo/child.mk`.

.PHONY: demo-child demo-child-install

demo-child-install: ## Install Playwright deps for the scripted child session
	cd demo/child && npm ci

demo-child: ## Build the student extension and run the Playwright beats
	cd student-extension && npm run build
	cd demo/child && npx playwright test --reporter=line
