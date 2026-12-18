"""Benchmark : fait tourner plusieurs algos sur LE MÊME jeu de test avec LES MÊMES métriques.

Un run MLflow par algo, regroupés dans une expérience par étape
("benchmark-detection", "benchmark-recognition"),
pour les comparer côte à côte dans l'interface MLflow.

Usage :
    python -m sudoku_cv.evaluation.benchmark --config benchmark.yaml

Branche : feature/evaluation
"""

from __future__ import annotations

import argparse
import time
from collections.abc import Callable, Iterable
from typing import Any

from sudoku_cv.core.config import load_config
from sudoku_cv.core.registry import CLASSIFIERS, DETECTORS, SOLVERS, Registry, load_all

STAGES: dict[str, Registry] = {
    "detection": DETECTORS,
    "recognition": CLASSIFIERS,
    "solver": SOLVERS,
}

# (entrée, vérité terrain) pour une étape. Fourni par sudoku_cv.data selon l'étape.
Sample = tuple[Any, Any]
# Fonction qui transforme (prédictions, vérités) en un dict de métriques.
MetricFn = Callable[[list[Any], list[Any]], dict[str, float]]


def run_algorithm(
    stage: str, name: str, params: dict[str, Any], samples: Iterable[Sample]
) -> tuple[list[Any], list[Any], float]:
    """Fait tourner un algo sur tous les échantillons ; renvoie (prédictions, vérités, latence moyenne ms)."""
    # Chargement des poids AVANT le chronomètre : la latence ne mesure que l'inférence.
    algo = STAGES[stage].create(name, **params).load()
    method = {"detection": "detect", "recognition": "predict", "solver": "solve"}[stage]
    run = getattr(algo, method)

    predictions, targets, durations = [], [], []
    for inputs, target in samples:
        start = time.perf_counter()
        predictions.append(run(inputs))
        durations.append((time.perf_counter() - start) * 1000)
        targets.append(target)
    mean_latency = sum(durations) / len(durations) if durations else 0.0
    return predictions, targets, mean_latency


def benchmark(
    stage: str, algorithms: dict[str, dict[str, Any]], samples: list[Sample], metric_fn: MetricFn
) -> dict[str, dict[str, float]]:
    """Compare tous les algos d'une étape et logge chacun comme un run MLflow."""
    import mlflow

    mlflow.set_experiment(f"benchmark-{stage}")
    report: dict[str, dict[str, float]] = {}
    for name, params in algorithms.items():
        with mlflow.start_run(run_name=name):
            mlflow.log_params({"algorithm": name, **params})
            predictions, targets, latency = run_algorithm(stage, name, params, samples)
            metrics = {**metric_fn(predictions, targets), "latency_ms": latency}
            mlflow.log_metrics(metrics)
            report[name] = metrics
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare les algos d'une étape du pipeline.")
    parser.add_argument("--config", default="benchmark.yaml")
    parser.add_argument("--stage", choices=sorted(STAGES), help="Limiter à une étape")
    args = parser.parse_args()

    load_all()
    cfg = load_config(args.config)
    stages = [args.stage] if args.stage else list(cfg["stages"])
    for stage in stages:
        # Chargement du jeu de test et choix des métriques : à brancher sur
        # sudoku_cv.data et sudoku_cv.evaluation.metrics (feature/evaluation).
        raise NotImplementedError(f"Chargement des données de test pour '{stage}' à implémenter")


if __name__ == "__main__":
    main()
