"""Rectification : coins -> homographie -> grille à plat -> 81 cases nettoyées.

Branche : feature/rectification
"""

from __future__ import annotations

import cv2
import numpy as np

from sudoku_cv.core.errors import InvalidImageError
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
    """Remet la grille à plat et la découpe en 81 cases prêtes pour le CNN.

    1. homographie coins -> carré size x size, puis warpPerspective ;
    2. seuillage adaptatif de la grille à plat (encre en blanc) ;
    3. pour chaque case : on retire une marge (les traits de la grille), on garde la
       plus grande tache proche du centre (le chiffre) et on ignore les restes de
       traits collés aux bords ;
    4. le chiffre est mis à l'échelle dans un carré de 20x20 puis centré par son
       centre de masse dans une image cell_size x cell_size, blanc sur noir :
       le même format que MNIST.

    ⚠️ Le CNN doit être entraîné sur des cases produites par CETTE fonction
    (même prétraitement à l'entraînement et en production).
    """
    gray = to_gray(image)
    corners = order_corners(detection.corners)
    target = np.array([[0, 0], [size - 1, 0], [size - 1, size - 1], [0, size - 1]], dtype=np.float32)
    homography = cv2.getPerspectiveTransform(corners, target)
    warped = cv2.warpPerspective(gray, homography, (size, size), flags=cv2.INTER_LINEAR)

    step = size / 9
    block = int(step / 2) | 1  # voisinage du seuillage : environ une demi-case, impair
    binary = cv2.adaptiveThreshold(
        cv2.GaussianBlur(warped, (3, 3), 0),
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        block,
        7,
    )

    cells: list[Image] = []
    empty: list[bool] = []
    for r in range(9):
        for c in range(9):
            y0, y1 = round(r * step), round((r + 1) * step)
            x0, x1 = round(c * step), round((c + 1) * step)
            digit = extract_digit(binary[y0:y1, x0:x1], cell_size)
            empty.append(digit is None)
            cells.append(digit if digit is not None else np.zeros((cell_size, cell_size), np.uint8))
    return RectifiedGrid(warped=warped, homography=homography, cells=cells, empty=empty)


def to_gray(image: Image) -> np.ndarray:
    """Image BGR, BGRA ou niveaux de gris (uint8) -> niveaux de gris."""
    if image is None or not isinstance(image, np.ndarray) or image.size == 0:
        raise InvalidImageError("Image vide ou illisible")
    if image.dtype != np.uint8:
        raise InvalidImageError(f"Image en {image.dtype}, attendu uint8")
    if image.ndim == 2:
        return image
    if image.ndim == 3 and image.shape[2] == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    if image.ndim == 3 and image.shape[2] == 4:
        return cv2.cvtColor(image, cv2.COLOR_BGRA2GRAY)
    raise InvalidImageError(f"Format d'image non supporté : {image.shape}")


def extract_digit(
    cell: np.ndarray,
    out_size: int = 28,
    margin: float = 0.1,
    min_area: float = 0.03,
    min_height: float = 0.3,
) -> np.ndarray | None:
    """Extrait le chiffre d'une case binaire (encre en blanc) ; None si la case est vide.

    margin      part de la case retirée sur chaque bord (traits de la grille)
    min_area    aire minimale du chiffre, en part de la case (élimine les taches)
    min_height  hauteur minimale du chiffre, en part de la case (élimine les points, tirets)
    """
    h, w = cell.shape
    m = round(margin * min(h, w))
    inner = np.ascontiguousarray(cell[m : h - m, m : w - m])
    ih, iw = inner.shape
    count, labels, stats, centroids = cv2.connectedComponentsWithStats(inner, connectivity=8)

    best, best_area = 0, 0
    for i in range(1, count):
        x, y, bw, bh, area = stats[i]
        cx, cy = centroids[i]
        # Un reste de trait de grille longe un bord : son centre est loin du milieu.
        if not (0.2 * iw < cx < 0.8 * iw and 0.2 * ih < cy < 0.8 * ih):
            continue
        if bh < min_height * ih or area < min_area * ih * iw:
            continue
        if area > best_area:
            best, best_area = i, area
    if not best:
        return None

    x, y, bw, bh, _ = stats[best]
    digit = (labels[y : y + bh, x : x + bw] == best).astype(np.uint8) * 255

    # Comme MNIST : le chiffre tient dans un carré de 20x20 (pour 28x28), proportions gardées…
    box = round(out_size * 20 / 28)
    scale = box / max(bw, bh)
    resized = cv2.resize(
        digit, (max(1, round(bw * scale)), max(1, round(bh * scale))), interpolation=cv2.INTER_AREA
    )

    # … puis il est centré par son centre de masse.
    rh, rw = resized.shape
    moments = cv2.moments(resized)
    cy, cx = (
        (moments["m01"] / moments["m00"], moments["m10"] / moments["m00"])
        if moments["m00"]
        else (rh / 2, rw / 2)
    )
    top = int(np.clip(round(out_size / 2 - cy), 0, out_size - rh))
    left = int(np.clip(round(out_size / 2 - cx), 0, out_size - rw))
    out = np.zeros((out_size, out_size), np.uint8)
    out[top : top + rh, left : left + rw] = resized
    return out
