"""Registres : associent un nom ("opencv", "yolo", "cnn"…) à une classe d'algo.

Le pipeline, le benchmark et l'API retrouvent les algos par leur nom :
ajouter un algo ne demande donc de toucher à aucun de ces fichiers.
"""

from __future__ import annotations

import importlib
import pkgutil
from collections.abc import Callable
from typing import Any, Generic, TypeVar

from .errors import AlgorithmNotFoundError
from .interfaces import DigitClassifier, GridDetector, SudokuSolver

T = TypeVar("T")


class Registry(Generic[T]):
    def __init__(self, kind: str, base: type[T]) -> None:
        self.kind = kind
        self.base = base
        self._classes: dict[str, type[T]] = {}

    def register(self, name: str) -> Callable[[type[T]], type[T]]:
        """Décorateur : @DETECTORS.register("opencv")."""

        def decorator(cls: type[T]) -> type[T]:
            if not issubclass(cls, self.base):
                raise TypeError(f"{cls.__name__} doit hériter de {self.base.__name__}")
            if name in self._classes:
                raise ValueError(f"{self.kind} '{name}' est déjà enregistré")
            cls.name = name
            self._classes[name] = cls
            return cls

        return decorator

    def create(self, name: str, **params: Any) -> T:
        if name not in self._classes:
            raise AlgorithmNotFoundError(f"{self.kind} inconnu : '{name}'. Disponibles : {self.names()}")
        return self._classes[name](**params)

    def names(self) -> list[str]:
        return sorted(self._classes)

    def __contains__(self, name: str) -> bool:
        return name in self._classes


DETECTORS: Registry[GridDetector] = Registry("detector", GridDetector)
CLASSIFIERS: Registry[DigitClassifier] = Registry("classifier", DigitClassifier)
SOLVERS: Registry[SudokuSolver] = Registry("solver", SudokuSolver)


def import_submodules(package_name: str) -> None:
    """Importe tous les modules d'un package pour que leurs @register s'exécutent.

    Appelé dans detection/__init__.py, recognition/__init__.py et solver/__init__.py :
    un nouveau fichier déposé dans le dossier est découvert automatiquement.
    """
    package = importlib.import_module(package_name)
    for module in pkgutil.iter_modules(package.__path__):
        if not module.name.startswith("_"):
            importlib.import_module(f"{package_name}.{module.name}")


def load_all() -> None:
    """Charge tous les algos disponibles (à appeler une fois au démarrage)."""
    for package in ("sudoku_cv.detection", "sudoku_cv.recognition", "sudoku_cv.solver"):
        import_submodules(package)
