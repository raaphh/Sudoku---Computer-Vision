"""Tests de la préparation des données (sans téléchargement)."""

from __future__ import annotations

import numpy as np

from sudoku_cv.core.geometry import check_corners
from sudoku_cv.data.build import corners_to_mask, corners_to_yolo
from sudoku_cv.data.split import group_split
from sudoku_cv.data.synth import _valid_solution, make_sample

SYNTH_CFG = {"canvas": [256, 320], "grids_per_image": [0, 1, 2, 3]}


def test_group_split_keeps_groups_together():
    ids = [f"img{i}" for i in range(60)]
    groups = [f"g{i // 4}" for i in range(60)]  # 15 groupes de 4 photos
    split = group_split(ids, groups, ["wt"] * 60, test_ratio=0.2, val_ratio=0.15, seed=0)
    by_group: dict[str, set[str]] = {}
    for i, g in zip(ids, groups):
        by_group.setdefault(g, set()).add(split[i])
    assert all(len(s) == 1 for s in by_group.values())
    assert set(split.values()) == {"train", "val", "test"}


def test_mask_and_yolo_box_from_corners():
    corners = [np.array([[10, 20], [60, 20], [60, 80], [10, 80]], np.float32)]
    mask = corners_to_mask((100, 200), corners)
    assert mask[50, 30] == 255 and mask[5, 5] == 0
    cls, cx, cy, w, h = corners_to_yolo((100, 200), corners).split()
    assert cls == "0"
    assert np.allclose([float(cx), float(cy), float(w), float(h)], [0.175, 0.5, 0.25, 0.6])


def test_synthetic_samples_have_valid_corners():
    rng = np.random.default_rng(0)
    for _ in range(5):
        img, quads, style = make_sample(rng, SYNTH_CFG, real_grids=[])
        assert img.ndim == 3 and style in {"screen", "photo"}
        for q in quads:
            check_corners(q, "synth")


def test_synthetic_digits_follow_sudoku_rules():
    sol = _valid_solution(np.random.default_rng(1))
    full = set(range(1, 10))
    assert all(set(sol[i]) == full and set(sol[:, i]) == full for i in range(9))
    assert all(set(sol[r : r + 3, c : c + 3].ravel()) == full for r in (0, 3, 6) for c in (0, 3, 6))
