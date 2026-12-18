"""Tests du contrat commun (core/)."""

import json
from pathlib import Path

import numpy as np
import pytest

from sudoku_cv.core import (
    DETECTORS,
    AlgorithmNotFoundError,
    CellPrediction,
    GridDetection,
    InvalidDetectionError,
    ModelNotLoadedError,
    SolveResult,
    SolveStatus,
    check_corners,
    load_all,
    set_seed,
    to_jsonable,
)
from sudoku_cv.core.config import PROJECT_ROOT, load_config
from sudoku_cv.core.interfaces import SudokuSolver
from sudoku_cv.core.types import PipelineResult

load_all()

SQUARE = np.array([[10, 10], [110, 10], [110, 110], [10, 110]], dtype=np.float32)


# --- vérification des coins -------------------------------------------------


def test_corners_ok():
    check_corners(SQUARE)
    # grille en perspective, toujours convexe et bien ordonnée
    check_corners(np.array([[20, 5], [120, 15], [100, 130], [0, 100]]))


@pytest.mark.parametrize(
    "corners, message",
    [
        (SQUARE[:3], "forme"),
        (SQUARE[::-1], "anti-horaire"),  # bas-gauche, bas-droit, haut-droit, haut-gauche
        (np.roll(SQUARE, 1, axis=0), "haut-gauche"),  # bon sens, mauvais premier coin
        (SQUARE[[0, 2, 1, 3]], "non convexe"),  # coins croisés
        (np.array([[0, 0], [1, 0], [np.nan, 1], [0, 1]]), "non finis"),
    ],
)
def test_corners_ko(corners, message):
    with pytest.raises(InvalidDetectionError, match=message):
        check_corners(corners)


# --- registre et cycle de vie ---------------------------------------------


def test_unknown_algorithm():
    with pytest.raises(AlgorithmNotFoundError, match="Disponibles"):
        DETECTORS.create("nexiste_pas")
    with pytest.raises(KeyError):  # reste attrapable comme une KeyError
        DETECTORS.create("nexiste_pas")


def test_load_is_called_once():
    class FakeSolver(SudokuSolver):
        calls = 0

        def _load(self):
            FakeSolver.calls += 1

        def solve(self, grid):
            return SolveResult(SolveStatus.SOLVED)

    solver = FakeSolver()
    assert not solver.is_loaded
    solver.load().load()
    assert solver.is_loaded and FakeSolver.calls == 1


def test_pipeline_refuses_unloaded_algos():
    from sudoku_cv.pipeline import SudokuPipeline

    pipeline = SudokuPipeline.from_names("opencv", "cnn", "constraint_prop", load=False)
    with pytest.raises(ModelNotLoadedError):
        pipeline.run(np.zeros((10, 10, 3), dtype=np.uint8))


# --- sérialisation ------------------------------------------------------------


def test_to_jsonable_skips_images():
    detection = GridDetection(corners=SQUARE, confidence=np.float32(0.9), mask=np.ones((500, 500)))
    result = PipelineResult(
        grids=[],
        overlay=np.zeros((500, 500, 3)),
        timings_ms={"detection": 1.5},
        algorithms={"detector": "opencv"},
    )
    data = to_jsonable(
        {
            "detection": detection,
            "result": result,
            "status": SolveStatus.INVALID,
            "prediction": CellPrediction(7, 0.8, [(7, 0.8), (1, 0.15)]),
        }
    )
    json.dumps(data)  # ne doit pas lever d'erreur
    assert "mask" not in data["detection"] and "overlay" not in data["result"]
    assert data["detection"]["corners"][1] == [110.0, 10.0]
    assert data["status"] == "invalid"


# --- config -------------------------------------------------------------------


def test_config_paths_are_absolute():
    cfg = load_config("pipeline.yaml")
    weights = Path(cfg["params"]["unet"]["weights"])
    assert weights.is_absolute() and weights == PROJECT_ROOT / "models/unet/best.pt"
    assert cfg["detector"] == "opencv"  # les valeurs qui ne sont pas des chemins ne bougent pas


# --- graine ---------------------------------------------------------------------


def test_set_seed_is_reproducible():
    set_seed(123)
    a = np.random.rand(3)
    set_seed(123)
    assert np.array_equal(a, np.random.rand(3))
