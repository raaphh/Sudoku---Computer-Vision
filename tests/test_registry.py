"""Vérifie que tous les algos prévus sont bien découverts et enregistrés."""

from sudoku_cv.core.interfaces import DigitClassifier, GridDetector, SudokuSolver
from sudoku_cv.core.registry import CLASSIFIERS, DETECTORS, SOLVERS, load_all

load_all()


def test_detectors_registered():
    assert {"opencv", "unet", "yolo"} <= set(DETECTORS.names())


def test_classifiers_registered():
    assert "cnn" in CLASSIFIERS


def test_solvers_registered():
    assert "constraint_prop" in SOLVERS


def test_create_returns_right_type():
    assert isinstance(DETECTORS.create("opencv"), GridDetector)
    assert isinstance(CLASSIFIERS.create("cnn"), DigitClassifier)
    assert isinstance(SOLVERS.create("constraint_prop"), SudokuSolver)
