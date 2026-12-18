"""Validation d'une grille lue AVANT résolution (partagé par tous les solveurs).

Branche : feature/solver
"""

from __future__ import annotations

from sudoku_cv.core.types import Grid, ValidationResult


def validate(grid: Grid) -> ValidationResult:
    """Vérifie la forme 9x9, les valeurs 0..9 et l'absence de doublons
    dans chaque ligne, colonne et carré 3x3. Renvoie les cases en conflit."""
    raise NotImplementedError("À implémenter sur feature/solver")
