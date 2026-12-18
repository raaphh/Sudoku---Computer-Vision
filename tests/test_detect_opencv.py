"""Tests du détecteur OpenCV sur des images synthétiques (pas besoin du dataset).

Les vraies images (photos, journaux, manuscrit) seront évaluées par le benchmark.
"""

from __future__ import annotations

import cv2
import numpy as np
import pytest

from sudoku_cv.core.errors import InvalidImageError
from sudoku_cv.core.geometry import check_corners
from sudoku_cv.core.registry import DETECTORS, load_all
from sudoku_cv.rectification import order_corners

load_all()

GRID_SIZE = 360


def draw_grid(size: int = GRID_SIZE, seed: int = 0) -> np.ndarray:
    """Une grille de Sudoku en niveaux de gris, avec quelques chiffres imprimés."""
    rng = np.random.default_rng(seed)
    img = np.full((size, size), 255, np.uint8)
    step = size / 9
    for i in range(10):
        thickness = 4 if i % 3 == 0 else 1
        p = min(int(round(i * step)), size - 2)
        cv2.line(img, (p, 0), (p, size - 1), 0, thickness)
        cv2.line(img, (0, p), (size - 1, p), 0, thickness)
    for r in range(9):
        for c in range(9):
            if rng.random() < 0.35:
                org = (int(c * step + step * 0.3), int(r * step + step * 0.75))
                cv2.putText(img, str(rng.integers(1, 10)), org, cv2.FONT_HERSHEY_SIMPLEX, 1.0, 0, 2)
    return img


def paste(canvas: np.ndarray, grid: np.ndarray, corners) -> np.ndarray:
    """Colle la grille sur le fond en la déformant vers les 4 coins donnés."""
    s = grid.shape[0] - 1
    src = np.array([[0, 0], [s, 0], [s, s], [0, s]], np.float32)
    dst = np.array(corners, np.float32)
    matrix = cv2.getPerspectiveTransform(src, dst)
    h, w = canvas.shape
    warped = cv2.warpPerspective(grid, matrix, (w, h), borderValue=255)
    mask = cv2.warpPerspective(np.full_like(grid, 255), matrix, (w, h)) > 0
    out = canvas.copy()
    out[mask] = warped[mask]
    return out


def blank(w: int = 900, h: int = 700) -> np.ndarray:
    return np.full((h, w), 235, np.uint8)


def max_corner_error(found, expected) -> float:
    return float(np.abs(np.asarray(found) - np.asarray(expected, np.float32)).max())


@pytest.fixture
def detector():
    return DETECTORS.create("opencv").load()


# --- order_corners ---------------------------------------------------------------

def test_order_corners_from_any_order():
    expected = np.array([[10, 10], [110, 20], [100, 120], [0, 100]], np.float32)
    for shuffled in ([2, 0, 3, 1], [3, 2, 1, 0], [1, 3, 0, 2]):
        ordered = order_corners(expected[shuffled])
        assert np.allclose(ordered, expected)
        check_corners(ordered)


# --- détection -------------------------------------------------------------------

def test_screenshot_grid(detector):
    corners = [[200, 150], [560, 150], [560, 510], [200, 510]]
    image = paste(blank(), draw_grid(), corners)
    found = detector.detect(image)
    assert len(found) == 1
    assert max_corner_error(found[0].corners, corners) < 8
    assert found[0].confidence >= 0.9


def test_photo_with_perspective(detector):
    corners = [[230, 120], [640, 170], [600, 580], [170, 520]]
    image = paste(blank(), draw_grid(), corners)
    image = cv2.GaussianBlur(image, (3, 3), 0)
    found = detector.detect(image)
    assert len(found) == 1
    assert max_corner_error(found[0].corners, corners) < 10
    check_corners(found[0].corners)


def test_color_image_with_noise(detector):
    corners = [[200, 150], [560, 150], [560, 510], [200, 510]]
    gray = paste(blank(), draw_grid(), corners)
    noise = np.random.default_rng(1).normal(0, 12, gray.shape)
    gray = np.clip(gray + noise, 0, 255).astype(np.uint8)
    found = detector.detect(cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR))
    assert len(found) == 1


def test_two_grids(detector):
    left = [[40, 200], [400, 200], [400, 560], [40, 560]]
    right = [[500, 160], [860, 190], [840, 540], [480, 520]]
    image = paste(paste(blank(), draw_grid(seed=1), left), draw_grid(seed=2), right)
    found = detector.detect(image)
    assert len(found) == 2
    # triées de gauche à droite quand elles sont à la même hauteur
    assert max_corner_error(found[0].corners, left) < 10
    assert max_corner_error(found[1].corners, right) < 10


def test_ignores_frame_that_is_not_a_grid(detector):
    image = blank()
    cv2.rectangle(image, (50, 50), (330, 330), 0, 4)  # cadre vide, sans lignes intérieures
    cv2.putText(image, "PUB", (120, 200), cv2.FONT_HERSHEY_SIMPLEX, 2.0, 0, 4)
    corners = [[450, 250], [810, 250], [810, 610], [450, 610]]
    image = paste(image, draw_grid(), corners)
    found = detector.detect(image)
    assert len(found) == 1
    assert max_corner_error(found[0].corners, corners) < 8


def test_no_grid(detector):
    assert detector.detect(blank()) == []


def test_large_image_is_downscaled_and_rescaled(detector):
    corners = [[800, 600], [2240, 600], [2240, 2040], [800, 2040]]
    image = paste(blank(3200, 2600), draw_grid(1440), corners)
    found = detector.detect(image)
    assert len(found) == 1
    assert max_corner_error(found[0].corners, corners) < 25  # ~8 px à l'échelle réduite


@pytest.mark.parametrize("bad", [None, np.zeros((0, 0), np.uint8), np.zeros((10, 10, 2), np.uint8)])
def test_invalid_image(detector, bad):
    with pytest.raises(InvalidImageError):
        detector.detect(bad)
