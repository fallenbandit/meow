# Makefile fragment: demo recording targets.
# Include from the root Makefile with: include scripts/demo/record.mk

.PHONY: demo-record

demo-record: ## Record a demo run to demo/recordings/ (macOS, requires ffmpeg)
	@scripts/demo/record.sh
