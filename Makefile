.PHONY: install test lint api benchmark mlflow up

install:            ## Installe le package + toutes les dépendances
	pip install -e ".[ml,api,dev]"

test:               ## Lance les tests
	pytest

lint:
	ruff check src api tests

api:                ## Lance l'API en local (hors Docker)
	uvicorn api.app.main:app --reload --port 8000

benchmark:          ## Compare tous les algos (résultats dans MLflow)
	python -m sudoku_cv.evaluation.benchmark --config benchmark.yaml

mlflow:             ## Interface MLflow sur http://localhost:5000
	mlflow ui --port 5000

up:                 ## Lance api + mlflow (+ front) avec Docker
	docker compose up --build
