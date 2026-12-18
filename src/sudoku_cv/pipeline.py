"""Pipeline complet : détection -> rectification -> lecture -> résolution -> superposition.

Les algos sont choisis par leur nom (config YAML ou paramètres de l'API) :
    pipeline = SudokuPipeline.from_names(detector="yolo", classifier="cnn", solver="constraint_prop")
    result = pipeline.run(image)
"""

from __future__ import annotations

import time
from contextlib import contextmanager
from typing import Any, Dict, Iterator, List, Optional

from sudoku_cv.core.config import load_config
from sudoku_cv.core.errors import ModelNotLoadedError
from sudoku_cv.core.geometry import check_corners
from sudoku_cv.core.interfaces import DigitClassifier, GridDetector, SudokuSolver
from sudoku_cv.core.registry import CLASSIFIERS, DETECTORS, SOLVERS, load_all
from sudoku_cv.core.types import (
    GridResult,
    Image,
    PipelineResult,
    SolveResult,
    SolveStatus,
)
from sudoku_cv.rectification import rectify
from sudoku_cv.rendering import draw_solutions
from sudoku_cv.solver import ocr_repair, validator


class SudokuPipeline:
    def __init__(
        self,
        detector: GridDetector,
        classifier: DigitClassifier,
        solver: SudokuSolver,
        use_repair: bool = True,
    ) -> None:
        self.detector = detector
        self.classifier = classifier
        self.solver = solver
        self.use_repair = use_repair

    @classmethod
    def from_names(
        cls,
        detector: str,
        classifier: str,
        solver: str,
        params: Optional[Dict[str, Dict[str, Any]]] = None,
        use_repair: bool = True,
        load: bool = True,
    ) -> "SudokuPipeline":
        """Construit le pipeline à partir des noms enregistrés dans les registres.

        load=True charge tout de suite les poids des modèles (une seule fois).
        """
        load_all()
        params = params or {}
        pipeline = cls(
            DETECTORS.create(detector, **params.get(detector, {})),
            CLASSIFIERS.create(classifier, **params.get(classifier, {})),
            SOLVERS.create(solver, **params.get(solver, {})),
            use_repair=use_repair,
        )
        if load:
            pipeline.load()
        return pipeline

    def load(self) -> "SudokuPipeline":
        """Charge les poids de tous les algos du pipeline."""
        for algo in (self.detector, self.classifier, self.solver):
            algo.load()
        return self

    @classmethod
    def from_config(cls, path: str = "pipeline.yaml") -> "SudokuPipeline":
        cfg = load_config(path)
        return cls.from_names(
            detector=cfg["detector"],
            classifier=cfg["classifier"],
            solver=cfg["solver"],
            params=cfg.get("params", {}),
            use_repair=cfg.get("use_repair", True),
        )

    def run(self, image: Image, render: bool = True) -> PipelineResult:
        """Traite une image. Une image sans grille donne un résultat avec grids=[]
        (c'est à l'API de décider d'en faire une erreur NoGridFoundError)."""
        for algo in (self.detector, self.classifier, self.solver):
            if not algo.is_loaded:
                raise ModelNotLoadedError(f"'{algo.name}' n'est pas chargé : appeler pipeline.load()")

        timings: Dict[str, float] = {}

        with _timer(timings, "detection"):
            detections = self.detector.detect(image)
        for detection in detections:
            check_corners(detection.corners, self.detector.name)

        results: List[GridResult] = []
        rectified_grids = []
        for detection in detections:
            with _timer(timings, "rectification"):
                rectified = rectify(image, detection)
            rectified_grids.append(rectified)

            with _timer(timings, "recognition"):
                predictions = self.classifier.predict(rectified.cells)
                # Les cases jugées vides par la rectification restent vides.
                read = [0 if empty else p.digit for p, empty in zip(predictions, rectified.empty)]
                grid = [read[r * 9 : (r + 1) * 9] for r in range(9)]

            with _timer(timings, "solving"):
                solve, repaired = self._solve(grid, predictions)
                if repaired:
                    for r, c, _, new in repaired:
                        grid[r][c] = new

            results.append(GridResult(detection, grid, predictions, solve, repaired))

        overlay = None
        if render and results:
            with _timer(timings, "rendering"):
                try:
                    overlay = draw_solutions(image, results, rectified_grids)
                except NotImplementedError:
                    # Superposition pas encore codée (feature/rendering) : on renvoie
                    # quand même les grilles lues et résolues, sans image.
                    overlay = None

        timings["total"] = sum(timings.values())
        return PipelineResult(
            grids=results,
            overlay=overlay,
            timings_ms=timings,
            algorithms={
                "detector": self.detector.name,
                "classifier": self.classifier.name,
                "solver": self.solver.name,
            },
        )

    def _solve(self, grid, predictions):
        """Valide, résout, et tente une réparation des erreurs de lecture si besoin.

        La réparation n'intervient que si la grille est invalide ou sans solution :
        une grille à plusieurs solutions est cohérente, et la « corriger » risquerait
        de changer un chiffre bien lu.
        """
        validation = validator.validate(grid)
        if validation.is_valid:
            result = self.solver.solve(grid)
            if result.status != SolveStatus.UNSOLVABLE or not self.use_repair:
                return result, []
        else:
            result = SolveResult(SolveStatus.INVALID, conflicts=validation.conflicts)
            if not self.use_repair:
                return result, []

        repaired = ocr_repair.repair(grid, predictions, self.solver)
        if repaired is None:
            return result, []
        _, repaired_result, changed_cells = repaired
        return repaired_result, changed_cells


@contextmanager
def _timer(timings: Dict[str, float], key: str) -> Iterator[None]:
    """Ajoute la durée du bloc (ms) à timings[key] (cumulé sur plusieurs grilles)."""
    start = time.perf_counter()
    try:
        yield
    finally:
        timings[key] = timings.get(key, 0.0) + (time.perf_counter() - start) * 1000
