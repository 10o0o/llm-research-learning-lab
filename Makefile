.DEFAULT_GOAL := help

.PHONY: help setup setup-gpu lint typecheck test check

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

check: lint typecheck test ## Run all deterministic checks
