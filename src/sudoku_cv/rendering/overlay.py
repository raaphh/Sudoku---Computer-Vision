"""Superposition : chiffres manquants dessinés à plat puis projetés avec
l'homographie inverse ; conflits en rouge pour les grilles invalides.

Branche : feature/rendering
"""

from __future__ import annotations

from typing import List

from sudoku_cv.core.types import GridResult, Image, RectifiedGrid


def draw_solutions(image: Image, results: List[GridResult], rectified: List[RectifiedGrid]) -> Image:
    """Renvoie une copie de l'image avec la solution de chaque grille superposée."""
    raise NotImplementedError("À implémenter sur feature/rendering")
