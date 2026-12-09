.DEFAULT_GOAL := help

.PHONY: help setup setup-gpu lint typecheck test validate sync-index status check

help: ## Show available targets
	@grep -E '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

setup: ## Install lightweight CPU dev environment via uv
	uv sync

setup-gpu: ## Install local GPU lab dependencies (PyTorch cu130)
	uv sync --extra gpu

lint: ## Run ruff linter
	uv run ruff check src tests

typecheck: ## Run mypy type checker
	uv run mypy src tests

test: ## Run pytest test suite
	uv run pytest

validate: ## Run Learning OS deterministic repository validation
	uv run learn validate

sync-index: ## Regenerate wiki/index.md from wiki frontmatter
	uv run learn sync-index

status: ## Show concise Learning OS status dashboard
	uv run learn status

check: lint typecheck test validate ## Run all deterministic checks
