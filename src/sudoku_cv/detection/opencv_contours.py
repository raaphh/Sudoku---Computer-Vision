"""Détecteur 1 : vision classique par contours (OpenCV). Baseline, sans apprentissage.

Étapes :
1. niveaux de gris + flou léger (retire le bruit) ;
2. seuillage adaptatif inversé : les traits deviennent blancs sur fond noir, même avec
   des ombres ou un éclairage inégal ;
3. contours (findContours) simplifiés en polygones (approxPolyDP) ; on garde les
   quadrilatères convexes, assez grands et à peu près carrés ;
4. vérification « c'est bien une grille » : on remet le quadrilatère à plat et on
   cherche les 8 lignes intérieures attendues. Ce score sert de confiance et élimine
   les cadres, photos ou encadrés qui ne sont pas des Sudoku ;
5. suppression des imbrications : un quadrilatère à l'intérieur d'une grille déjà
   retenue (carré 3x3, case, bord intérieur du trait) est ignoré.

Limites connues (à documenter dans le benchmark) : grille froissée ou courbée,
bord caché, page très chargée. Ce sont les cas qui justifient U-Net et YOLO.

Branche : feature/detect-opencv
"""

from __future__ import annotations

import cv2
import numpy as np

from sudoku_cv.core.errors import InvalidImageError
from sudoku_cv.core.interfaces import GridDetector
from sudoku_cv.core.registry import DETECTORS
from sudoku_cv.core.types import GridDetection, Image
from sudoku_cv.rectification import order_corners

# Valeurs par défaut ; chacune peut être changée dans configs/pipeline.yaml (params.opencv).
DEFAULTS = {
    "max_dim": 1200,  # l'image est réduite à cette taille max pour aller vite
    "blur_kernel": 5,  # taille du flou gaussien (impair)
    "adaptive_block_size": 11,  # voisinage du seuillage adaptatif (impair)
    "adaptive_c": 2,  # constante soustraite au seuil local
    "min_area_ratio": 0.01,  # aire minimale d'une grille / aire de l'image
    "approx_epsilon": 0.02,  # tolérance de approxPolyDP, en fraction du périmètre
    "min_side_ratio": 0.5,  # plus petit côté / plus grand côté (perspective tolérée)
    "min_grid_score": 0.6,  # part des 16 lignes intérieures retrouvées
}

_CHECK_SIZE = 252  # taille de la grille remise à plat pour la vérification (9 x 28)


@DETECTORS.register("opencv")
class OpenCVContourDetector(GridDetector):
    """Renvoie toutes les grilles trouvées, de haut en bas puis de gauche à droite."""

    def _load(self) -> None:
        self.cfg = {**DEFAULTS, **self.params}

    def detect(self, image: Image) -> list[GridDetection]:
        if not self.is_loaded:  # utilisable aussi sans passer par le pipeline
            self.load()
        gray = _to_gray(image)
        scale = min(1.0, self.cfg["max_dim"] / max(gray.shape))
        if scale < 1.0:
            gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

        binary = self._binarize(gray)
        candidates = self._quadrilaterals(binary)

        detections: list[GridDetection] = []
        accepted: list[np.ndarray] = []
        for corners in candidates:  # du plus grand au plus petit
            if any(_inside(corners, outer) for outer in accepted):
                continue
            score = _grid_score(binary, corners)
            if score < self.cfg["min_grid_score"]:
                continue
            accepted.append(corners)
            detections.append(
                GridDetection(corners=(corners / scale).astype(np.float32), confidence=float(score))
            )

        return _reading_order(detections)

    def _binarize(self, gray: np.ndarray) -> np.ndarray:
        k = _odd(self.cfg["blur_kernel"])
        blurred = cv2.GaussianBlur(gray, (k, k), 0)
        binary = cv2.adaptiveThreshold(
            blurred,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV,
            _odd(self.cfg["adaptive_block_size"]),
            self.cfg["adaptive_c"],
        )
        # Referme les petites coupures dans les traits de la grille.
        return cv2.morphologyEx(binary, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))

    def _quadrilaterals(self, binary: np.ndarray) -> list[np.ndarray]:
        """Quadrilatères convexes, assez grands et à peu près carrés, du plus grand au plus petit."""
        min_area = self.cfg["min_area_ratio"] * binary.shape[0] * binary.shape[1]
        contours, _ = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

        quads: list[tuple[float, np.ndarray]] = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < min_area:
                continue
            approx = cv2.approxPolyDP(
                contour, self.cfg["approx_epsilon"] * cv2.arcLength(contour, True), True
            )
            if len(approx) != 4 or not cv2.isContourConvex(approx):
                continue
            corners = order_corners(approx.reshape(4, 2))
            sides = [np.linalg.norm(corners[i] - corners[(i + 1) % 4]) for i in range(4)]
            if min(sides) / max(sides) < self.cfg["min_side_ratio"]:
                continue
            quads.append((area, corners))
        quads.sort(key=lambda item: item[0], reverse=True)
        return [corners for _, corners in quads]


def _to_gray(image: Image) -> np.ndarray:
    if image is None or not isinstance(image, np.ndarray) or image.size == 0:
        raise InvalidImageError("Image vide ou illisible")
    if image.ndim == 2:
        gray = image
    elif image.ndim == 3 and image.shape[2] == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    elif image.ndim == 3 and image.shape[2] == 4:
        gray = cv2.cvtColor(image, cv2.COLOR_BGRA2GRAY)
    else:
        raise InvalidImageError(f"Format d'image non supporté : {image.shape}")
    if gray.dtype != np.uint8:
        raise InvalidImageError(f"Image en {gray.dtype}, attendu uint8")
    return gray


def _reading_order(detections: list[GridDetection]) -> list[GridDetection]:
    """Trie les grilles dans l'ordre de lecture : par rangée, puis de gauche à droite.

    Deux grilles sont dans la même rangée si leurs centres sont à moins d'une
    demi-hauteur de grille l'un de l'autre (elles peuvent être un peu décalées).
    """
    remaining = sorted(detections, key=lambda d: float(d.corners[:, 1].mean()))
    ordered: list[GridDetection] = []
    while remaining:
        first = remaining[0]
        half_height = float(np.ptp(first.corners[:, 1])) / 2
        top = float(first.corners[:, 1].mean())
        row = [d for d in remaining if float(d.corners[:, 1].mean()) - top <= half_height]
        in_row = {id(d) for d in row}
        remaining = [d for d in remaining if id(d) not in in_row]
        ordered.extend(sorted(row, key=lambda d: float(d.corners[:, 0].mean())))
    return ordered


def _odd(value: int) -> int:
    value = int(value)
    return value if value % 2 else value + 1


def _inside(corners: np.ndarray, outer: np.ndarray) -> bool:
    """Le centre du quadrilatère est-il dans une grille déjà retenue ?"""
    cx, cy = corners.mean(axis=0)
    return cv2.pointPolygonTest(outer.reshape(-1, 1, 2), (float(cx), float(cy)), False) >= 0


def _grid_score(binary: np.ndarray, corners: np.ndarray) -> float:
    """Part des 16 lignes intérieures (8 verticales, 8 horizontales) retrouvées.

    On remet le quadrilatère à plat, puis on mesure, autour de chaque position
    attendue (k/9 de la largeur), la part de pixels « encre » sur la colonne ou
    la ligne la plus remplie. Un trait de grille traverse presque toute la grille ;
    un chiffre, non.
    """
    s = _CHECK_SIZE
    target = np.array([[0, 0], [s - 1, 0], [s - 1, s - 1], [0, s - 1]], dtype=np.float32)
    matrix = cv2.getPerspectiveTransform(corners.astype(np.float32), target)
    flat = cv2.warpPerspective(binary, matrix, (s, s)) > 0
    flat = cv2.dilate(flat.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0

    margin = s // 9 // 4  # tolérance autour de la position attendue
    cols, rows = flat.mean(axis=0), flat.mean(axis=1)
    found = 0
    for k in range(1, 9):
        pos = round(k * s / 9)
        window = slice(max(0, pos - margin), min(s, pos + margin + 1))
        found += cols[window].max() > 0.6
        found += rows[window].max() > 0.6
    return found / 16
