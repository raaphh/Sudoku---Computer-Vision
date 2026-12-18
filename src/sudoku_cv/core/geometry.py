"""Vérification du contrat des coins renvoyés par les détecteurs.

Le pipeline appelle `check_corners` sur chaque détection : un détecteur qui
rend des coins dans le désordre est repéré tout de suite, au lieu de produire
une grille retournée ou en miroir plus loin dans la chaîne.
"""

from __future__ import annotations

import numpy as np

from .errors import InvalidDetectionError
from .types import Corners


def _cross_z(o: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    """Composante z du produit vectoriel (a - o) x (b - o)."""
    return float((a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]))


def check_corners(corners: Corners, detector: str = "?") -> None:
    """Lève InvalidDetectionError si les coins ne respectent pas le contrat :

    - tableau (4, 2) de nombres finis ;
    - quadrilatère convexe, non dégénéré ;
    - ordre haut-gauche, haut-droit, bas-droit, bas-gauche, c.-à-d. sens horaire
      à l'écran (axe y vers le bas) et premier coin = celui où x + y est minimal
      (même convention que rectification.order_corners).
    """
    pts = np.asarray(corners, dtype=np.float64)
    prefix = f"Détecteur '{detector}' : "
    if pts.shape != (4, 2):
        raise InvalidDetectionError(f"{prefix}coins de forme {pts.shape}, attendu (4, 2)")
    if not np.all(np.isfinite(pts)):
        raise InvalidDetectionError(f"{prefix}coins non finis (NaN / inf)")

    turns = [_cross_z(pts[i], pts[(i + 1) % 4], pts[(i + 2) % 4]) for i in range(4)]
    if not all(t > 0 for t in turns):
        if all(t < 0 for t in turns):
            raise InvalidDetectionError(f"{prefix}coins en sens anti-horaire (utiliser order_corners)")
        raise InvalidDetectionError(f"{prefix}quadrilatère non convexe ou dégénéré")

    if int(np.argmin(pts.sum(axis=1))) != 0:
        raise InvalidDetectionError(
            f"{prefix}le premier coin n'est pas le haut-gauche (utiliser order_corners)"
        )
