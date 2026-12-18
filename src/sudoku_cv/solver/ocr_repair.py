"""Réparation des erreurs de lecture grâce aux confiances du classifieur.

Si la grille lue est invalide ou sans solution, on remplace les cases les moins
sûres par leur 2e choix (CellPrediction.ranking) jusqu'à obtenir une grille
valide avec une solution unique.

Branche : feature/solver
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from sudoku_cv.core.interfaces import SudokuSolver
from sudoku_cv.core.types import CellPrediction, Grid, SolveResult


def repair(
    predictions: List[CellPrediction],
    solver: SudokuSolver,
    max_cells: int = 3,
) -> Optional[Tuple[Grid, SolveResult, List[Tuple[int, int, int, int]]]]:
    """Renvoie (grille corrigée, résultat, cases corrigées) ou None si aucune correction ne marche."""
    raise NotImplementedError("À implémenter sur feature/solver")
