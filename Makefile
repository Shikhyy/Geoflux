.PHONY: install test lint typecheck demo-validate demo-backtest api web
install:
	python -m pip install -e ".[dev]"

test:
	pytest -q

lint:
	ruff check packages/engine apps/api scripts

typecheck:
	mypy packages/engine/src apps/api

demo-validate:
	python -m geoflux_engine.cli validate --data-dir data/demo

demo-backtest:
	python -m geoflux_engine.cli backtest --data-dir data/demo --config config/strategy.yaml --out reports/demo

api:
	uvicorn apps.api.geoflux_api.main:app --reload --port 8000

web:
	cd apps/web && npm run dev
