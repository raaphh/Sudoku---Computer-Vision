"""Rectification : coins -> homographie -> grille à plat -> 81 cases nettoyées.

Branche : feature/rectification
"""

from __future__ import annotations

import numpy as np

from sudoku_cv.core.types import Corners, GridDetection, Image, RectifiedGrid


def order_corners(points: Corners) -> Corners:
    """Remet 4 points dans l'ordre haut-gauche, haut-droit, bas-droit, bas-gauche.

    Les points sont triés par angle autour de leur centre (sens horaire à l'écran,
    car l'axe y descend), puis on fait tourner la liste pour que le premier soit le
    haut-gauche, c.-à-d. celui où x + y est minimal. Cette méthode reste juste pour
    une grille très inclinée, contrairement au simple tri sur x + y et x - y.
    Même convention que core.geometry.check_corners.
    """
    pts = np.asarray(points, dtype=np.float32).reshape(4, 2)
    center = pts.mean(axis=0)
    angles = np.arctan2(pts[:, 1] - center[1], pts[:, 0] - center[0])
    pts = pts[np.argsort(angles)]
    first = int(np.argmin(pts.sum(axis=1)))
    return np.roll(pts, -first, axis=0)


def rectify(image: Image, detection: GridDetection, size: int = 450, cell_size: int = 28) -> RectifiedGrid:
    """warpPerspective, découpe 9x9, retrait des traits de grille,
    centrage du chiffre, redimensionnement, détection des cases vides."""
    raise NotImplementedError("À implémenter sur feature/rectification")
