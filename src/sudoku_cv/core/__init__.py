"""Contrat commun du projet : types, interfaces, registres, erreurs, config."""

from .errors import (
    AlgorithmNotFoundError,
    ConfigError,
    InvalidDetectionError,
    InvalidImageError,
    ModelNotLoadedError,
    NoGridFoundError,
    SudokuCVError,
)
from .geometry import check_corners
from .interfaces import Algorithm, DigitClassifier, GridDetector, SudokuSolver
from .registry import CLASSIFIERS, DETECTORS, SOLVERS, load_all
from .seed import set_seed
from .serialization import to_jsonable
from .types import (
    CellPrediction,
    Condition,
    Grid,
    GridAnnotation,
    GridDetection,
    GridResult,
    ImageAnnotation,
    PipelineResult,
    RectifiedGrid,
    SolveResult,
    SolveStatus,
    ValidationResult,
)

__all__ = [  # noqa: RUF022
    # interfaces + registres
    "Algorithm",
    "GridDetector",
    "DigitClassifier",
    "SudokuSolver",
    "DETECTORS",
    "CLASSIFIERS",
    "SOLVERS",
    "load_all",
    # erreurs
    "SudokuCVError",
    "InvalidImageError",
    "NoGridFoundError",
    "InvalidDetectionError",
    "ModelNotLoadedError",
    "AlgorithmNotFoundError",
    "ConfigError",
    # types du pipeline
    "CellPrediction",
    "Grid",
    "GridDetection",
    "GridResult",
    "PipelineResult",
    "RectifiedGrid",
    "SolveResult",
    "SolveStatus",
    "ValidationResult",
    # vérité terrain
    "Condition",
    "GridAnnotation",
    "ImageAnnotation",
    # outils
    "check_corners",
    "set_seed",
    "to_jsonable",
]
