"""Rectification : coins -> homographie -> grille à plat -> 81 cases nettoyées.

Branche : feature/rectification
"""

from __future__ import annotations

from sudoku_cv.core.types import Corners, GridDetection, Image, RectifiedGrid


def order_corners(points: Corners) -> Corners:
    """Remet 4 points dans l'ordre haut-gauche, haut-droit, bas-droit, bas-gauche."""
    raise NotImplementedError("À implémenter sur feature/rectification")


def rectify(image: Image, detection: GridDetection, size: int = 450, cell_size: int = 28) -> RectifiedGrid:
    """warpPerspective, découpe 9x9, retrait des traits de grille,
    centrage du chiffre, redimensionnement, détection des cases vides."""
    raise NotImplementedError("À implémenter sur feature/rectification")
