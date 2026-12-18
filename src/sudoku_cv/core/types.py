"""Types de données qui circulent entre les étapes du pipeline.

C'est le contrat commun : chaque algorithme (détecteur, classifieur, solveur)
consomme et produit ces types, ce qui les rend interchangeables.

Les champs lourds (images, masques) sont marqués `metadata=NO_JSON` :
`core.serialization.to_jsonable` les ignore quand l'API renvoie un résultat.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple

import numpy as np

# Marqueur des champs à ne pas inclure dans les réponses JSON de l'API.
NO_JSON = {"json": False}

# Image OpenCV : tableau HxWx3 (BGR, uint8) ou HxW (niveaux de gris).
Image = np.ndarray

# Grille 9x9 : 0 = case vide, 1..9 = chiffre.
Grid = List[List[int]]

# 4 coins (x, y) en pixels dans l'image d'origine.
# Ordre imposé : haut-gauche, haut-droit, bas-droit, bas-gauche.
Corners = np.ndarray  # shape (4, 2), float32


@dataclass
class GridDetection:
    """Une grille trouvée par un détecteur."""

    corners: Corners
    confidence: float = 1.0
    # Masque binaire optionnel (U-Net), même taille que l'image d'origine.
    mask: Optional[np.ndarray] = field(default=None, metadata=NO_JSON)
    # Boîte englobante optionnelle (YOLO) : x1, y1, x2, y2.
    bbox: Optional[Tuple[float, float, float, float]] = None


@dataclass
class RectifiedGrid:
    """Une grille remise à plat et découpée en 81 cases."""

    warped: Image = field(metadata=NO_JSON)
    # Homographie image d'origine -> grille à plat (3x3). Son inverse sert à la superposition.
    homography: np.ndarray
    # 81 cases, ordre ligne par ligne, prêtes pour le classifieur.
    cells: List[Image] = field(metadata=NO_JSON)
    # True si la case est jugée vide sans passer par le classifieur.
    empty: List[bool]


@dataclass
class CellPrediction:
    """Lecture d'une case par le classifieur de chiffres."""

    digit: int  # 0 = vide, 1..9
    confidence: float
    # Classement complet (chiffre, probabilité), du plus probable au moins probable.
    # Utilisé par la réparation des erreurs de lecture.
    ranking: List[Tuple[int, float]] = field(default_factory=list)


class SolveStatus(str, Enum):
    SOLVED = "solved"
    INVALID = "invalid"  # doublon dans une ligne / colonne / carré
    UNSOLVABLE = "unsolvable"  # cohérente mais sans solution
    MULTIPLE_SOLUTIONS = "multiple_solutions"  # une solution renvoyée, mais pas unique


@dataclass
class ValidationResult:
    is_valid: bool
    # Cases en conflit (ligne, colonne), à surligner dans le front.
    conflicts: List[Tuple[int, int]] = field(default_factory=list)


@dataclass
class SolveResult:
    status: SolveStatus
    solution: Optional[Grid] = None
    conflicts: List[Tuple[int, int]] = field(default_factory=list)
    # Statistiques propres à l'algo (nœuds explorés, retours arrière…).
    stats: Dict[str, float] = field(default_factory=dict)


@dataclass
class GridResult:
    """Résultat complet pour une grille de l'image."""

    detection: GridDetection
    read_grid: Grid
    predictions: List[CellPrediction]
    solve: SolveResult
    # Cases corrigées par la réparation : (ligne, colonne, ancien, nouveau).
    repaired_cells: List[Tuple[int, int, int, int]] = field(default_factory=list)


@dataclass
class PipelineResult:
    grids: List[GridResult]
    overlay: Optional[Image] = field(metadata=NO_JSON)
    # Latence de chaque étape en millisecondes.
    timings_ms: Dict[str, float]
    # Algos utilisés pour ce résultat, ex. {"detector": "yolo", ...}.
    algorithms: Dict[str, str]


# ---------------------------------------------------------------------------
# Vérité terrain : format UNIQUE partagé par data/, training/ et evaluation/.
# ---------------------------------------------------------------------------


class Condition(str, Enum):
    """Conditions de prise de vue, pour découper les métriques du benchmark."""

    SCREENSHOT = "screenshot"  # capture d'écran, chiffres imprimés nets
    PHOTO_CLEAN = "photo_clean"  # photo d'un journal / livre, bonne lumière, peu de perspective
    PHOTO_HARD = "photo_hard"  # froissée, mal éclairée, très de biais, partiellement cachée
    HANDWRITTEN = "handwritten"  # chiffres écrits à la main sur la grille


@dataclass
class GridAnnotation:
    """Une grille annotée dans une image."""

    # 4 coins dans l'ordre haut-gauche, haut-droit, bas-droit, bas-gauche.
    corners: Corners
    # Chiffres présents dans la grille (0 = vide). None si pas encore annotés.
    digits: Optional[Grid] = None
    # Cases écrites à la main (ligne, colonne), pour séparer imprimé / manuscrit.
    handwritten_cells: List[Tuple[int, int]] = field(default_factory=list)


@dataclass
class ImageAnnotation:
    """Une image du dataset et toutes ses grilles annotées."""

    image_path: str
    grids: List[GridAnnotation]
    condition: Condition
    # Identifie la source réelle (même page photographiée plusieurs fois = même source_id).
    # Le split train/val/test se fait PAR source_id pour éviter toute fuite.
    source_id: str
