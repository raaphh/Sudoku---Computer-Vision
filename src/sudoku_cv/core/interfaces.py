"""Interfaces que chaque algorithme doit respecter.

Pour ajouter un algo : hériter de la bonne interface, implémenter la méthode
abstraite, et décorer la classe avec le registre correspondant
(voir docs/adding-an-algorithm.md).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, List

from .types import CellPrediction, Grid, GridDetection, Image, SolveResult


class Algorithm(ABC):
    """Base commune : nom, paramètres (tracés dans MLflow) et cycle de vie.

    Cycle de vie :
        algo = DETECTORS.create("unet", weights="models/unet/best.pt")  # rapide, rien de chargé
        algo.load()                                                       # charge les poids, UNE fois
        algo.detect(image)                                                # inférence

    Un algo entraîné (U-Net, YOLO, CNN) surcharge `_load()` pour lire ses poids.
    Un algo sans poids (OpenCV, solveur) n'a rien à faire : `_load()` est vide.
    L'API charge tout au démarrage : le chargement ne compte jamais dans la latence.
    """

    #: Rempli automatiquement par le registre (@DETECTORS.register("...")).
    name: str = "unnamed"

    def __init__(self, **params: Any) -> None:
        self.params = params
        self._loaded = False

    def load(self) -> "Algorithm":
        """Charge les ressources de l'algo (poids, modèle…). Sans effet si déjà fait."""
        if not self._loaded:
            self._load()
            self._loaded = True
        return self

    def _load(self) -> None:
        """À surcharger par les algos qui ont des poids à charger."""

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    def describe(self) -> dict:
        """Infos exposées par l'API (/models) et loggées dans MLflow."""
        return {"name": self.name, "params": self.params, "loaded": self._loaded}


class GridDetector(Algorithm):
    """Trouve toutes les grilles d'une image et renvoie leurs 4 coins."""

    @abstractmethod
    def detect(self, image: Image) -> List[GridDetection]:
        """Renvoie une GridDetection par grille trouvée (liste vide si aucune).

        Les coins doivent être dans l'ordre : haut-gauche, haut-droit,
        bas-droit, bas-gauche (utiliser rectification.order_corners).
        """


class DigitClassifier(Algorithm):
    """Lit le chiffre de chaque case."""

    @abstractmethod
    def predict(self, cells: List[Image]) -> List[CellPrediction]:
        """Une prédiction par case, dans le même ordre. 0 = case vide."""


class SudokuSolver(Algorithm):
    """Résout une grille 9x9 déjà validée."""

    @abstractmethod
    def solve(self, grid: Grid) -> SolveResult:
        """Renvoie SOLVED, UNSOLVABLE ou MULTIPLE_SOLUTIONS.

        La détection des doublons (INVALID) est faite avant, par solver.validator.
        """
