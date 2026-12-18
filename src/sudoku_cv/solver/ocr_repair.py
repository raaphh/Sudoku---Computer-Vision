"""Réparation des erreurs de lecture grâce aux confiances du classifieur.

Si la grille lue est invalide ou sans solution, on remplace les cases les moins
sûres par leur 2e choix (CellPrediction.ranking) jusqu'à obtenir une grille
valide avec une solution unique.

Branche : feature/solver
"""

from __future__ import annotations

from sudoku_cv.core.interfaces import SudokuSolver
from sudoku_cv.core.types import CellPrediction, Grid, SolveResult


def repair(
    predictions: list[CellPrediction],
    solver: SudokuSolver,
    max_cells: int = 3,
) -> tuple[Grid, SolveResult, list[tuple[int, int, int, int]]] | None:
    """Renvoie (grille corrigée, résultat, cases corrigées) ou None si aucune correction ne marche."""
    raise NotImplementedError("À implémenter sur feature/solver")
