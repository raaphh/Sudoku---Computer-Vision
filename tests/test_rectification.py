"""Tests de la rectification sur des grilles synthétiques dont on connaît les chiffres."""

from __future__ import annotations

import cv2
import numpy as np
import pytest

from sudoku_cv.core.errors import InvalidImageError
from sudoku_cv.core.registry import DETECTORS, load_all
from sudoku_cv.core.types import GridDetection
from sudoku_cv.rectification import rectify

load_all()

SIZE = 450


def make_grid(seed: int = 0, fill: float = 0.4, size: int = SIZE):
    """Grille synthétique + la vérité terrain des chiffres (0 = vide)."""
    rng = np.random.default_rng(seed)
    img = np.full((size, size), 255, np.uint8)
    step = size / 9
    for i in range(10):
        p = min(int(round(i * step)), size - 2)
        thickness = 4 if i % 3 == 0 else 1
        cv2.line(img, (p, 0), (p, size - 1), 0, thickness)
        cv2.line(img, (0, p), (size - 1, p), 0, thickness)
    digits = np.zeros((9, 9), int)
    for r in range(9):
        for c in range(9):
            if rng.random() < fill:
                d = int(rng.integers(1, 10))
                digits[r, c] = d
                org = (int(c * step + step * 0.3), int(r * step + step * 0.75))
                cv2.putText(img, str(d), org, cv2.FONT_HERSHEY_SIMPLEX, 1.2, 0, 2)
    return img, digits


def paste(canvas, grid, corners):
    s = grid.shape[0] - 1
    src = np.array([[0, 0], [s, 0], [s, s], [0, s]], np.float32)
    matrix = cv2.getPerspectiveTransform(src, np.array(corners, np.float32))
    h, w = canvas.shape
    warped = cv2.warpPerspective(grid, matrix, (w, h), borderValue=255)
    mask = cv2.warpPerspective(np.full_like(grid, 255), matrix, (w, h)) > 0
    out = canvas.copy()
    out[mask] = warped[mask]
    return out


def empty_truth(digits):
    return [bool(d == 0) for d in digits.flatten()]


def detection(corners):
    return GridDetection(corners=np.array(corners, np.float32))


def check_cells(result, digits):
    assert result.empty == empty_truth(digits)
    for cell, is_empty in zip(result.cells, result.empty):
        assert cell.shape == (28, 28) and cell.dtype == np.uint8
        if is_empty:
            assert cell.max() == 0
        else:
            # blanc sur noir, centré comme MNIST
            assert cell.max() >= 200
            m = cv2.moments(cell)
            assert abs(m["m10"] / m["m00"] - 14) <= 2 and abs(m["m01"] / m["m00"] - 14) <= 2


def test_flat_grid():
    grid, digits = make_grid()
    result = rectify(grid, detection([[0, 0], [SIZE - 1, 0], [SIZE - 1, SIZE - 1], [0, SIZE - 1]]))
    assert result.warped.shape == (SIZE, SIZE)
    assert len(result.cells) == 81
    check_cells(result, digits)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_grid_in_perspective(seed):
    grid, digits = make_grid(seed)
    corners = [[230, 120], [700, 170], [660, 640], [170, 580]]
    image = paste(np.full((760, 900), 230, np.uint8), grid, corners)
    result = rectify(cv2.cvtColor(image, cv2.COLOR_GRAY2BGR), detection(corners))
    check_cells(result, digits)


def test_homography_maps_corners_to_square():
    corners = np.array([[230, 120], [700, 170], [660, 640], [170, 580]], np.float32)
    grid, _ = make_grid()
    image = paste(np.full((760, 900), 230, np.uint8), grid, corners)
    result = rectify(image, detection(corners))
    projected = cv2.perspectiveTransform(corners.reshape(-1, 1, 2), result.homography).reshape(4, 2)
    assert np.allclose(projected, [[0, 0], [SIZE - 1, 0], [SIZE - 1, SIZE - 1], [0, SIZE - 1]], atol=0.5)


def test_corners_in_any_order():
    grid, digits = make_grid(4)
    corners = [[230, 120], [700, 170], [660, 640], [170, 580]]
    image = paste(np.full((760, 900), 230, np.uint8), grid, corners)
    shuffled = [corners[i] for i in (2, 0, 3, 1)]
    check_cells(rectify(image, detection(shuffled)), digits)


def test_empty_grid():
    grid, digits = make_grid(fill=0.0)
    result = rectify(grid, detection([[0, 0], [SIZE - 1, 0], [SIZE - 1, SIZE - 1], [0, SIZE - 1]]))
    assert all(result.empty)


def test_with_noise():
    grid, digits = make_grid(5)
    corners = [[200, 150], [650, 150], [650, 600], [200, 600]]
    image = paste(np.full((760, 900), 230, np.uint8), grid, corners)
    noise = np.random.default_rng(0).normal(0, 10, image.shape)
    image = np.clip(image + noise, 0, 255).astype(np.uint8)
    check_cells(rectify(image, detection(corners)), digits)


def test_end_to_end_with_opencv_detector():
    grid, digits = make_grid(6)
    corners = [[230, 120], [700, 170], [660, 640], [170, 580]]
    image = paste(np.full((760, 900), 230, np.uint8), grid, corners)
    found = DETECTORS.create("opencv").load().detect(image)
    assert len(found) == 1
    check_cells(rectify(image, found[0]), digits)


def test_invalid_image():
    with pytest.raises(InvalidImageError):
        rectify(None, detection([[0, 0], [10, 0], [10, 10], [0, 10]]))
