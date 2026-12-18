"""Construit tout data/processed/ et data/splits/ à partir des sources (`make data`).

    python -m sudoku_cv.data.build [--config data.yaml] [--n-synth 400]

Sorties (une ligne par image dans index.csv) :
    processed/images/<id>.jpg     image (côté max = max_side)
    processed/masks/<id>.png      masque U-Net, 255 = grille
    processed/labels/<id>.txt     boîtes YOLO "0 cx cy w h" (normalisées)
    processed/yolo/data.yaml      dataset Ultralytics prêt à l'emploi (+ train/val/test.txt)
    splits/{train,val,test}.txt   ids des images RÉELLES ; les synthétiques sont toujours en train
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np
import yaml

from sudoku_cv.core.config import load_config
from sudoku_cv.core.seed import set_seed
from sudoku_cv.data.sources import download_wichtounet, load_labelme, load_wichtounet
from sudoku_cv.data.split import group_split
from sudoku_cv.data.synth import make_sample

SYNTH_TAG = {"screen": "screenshot", "photo": "photo_hard", "real_collage": "photo_hard"}


def corners_to_mask(shape_hw: tuple[int, int], corners: list[np.ndarray]) -> np.ndarray:
    mask = np.zeros(shape_hw, np.uint8)
    for c in corners:
        cv2.fillPoly(mask, [np.round(c).astype(np.int32)], 255)
    return mask


def corners_to_yolo(shape_hw: tuple[int, int], corners: list[np.ndarray]) -> str:
    h, w = shape_hw
    lines = []
    for c in corners:
        x0, y0 = np.clip(c.min(0), 0, [w, h])
        x1, y1 = np.clip(c.max(0), 0, [w, h])
        lines.append(
            f"0 {(x0 + x1) / 2 / w:.6f} {(y0 + y1) / 2 / h:.6f} {(x1 - x0) / w:.6f} {(y1 - y0) / h:.6f}"
        )
    return "\n".join(lines) + ("\n" if lines else "")


def _save(out: Path, sid: str, img: np.ndarray, corners: list[np.ndarray]) -> None:
    cv2.imwrite(str(out / "images" / f"{sid}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
    cv2.imwrite(str(out / "masks" / f"{sid}.png"), corners_to_mask(img.shape[:2], corners))
    (out / "labels" / f"{sid}.txt").write_text(corners_to_yolo(img.shape[:2], corners))


def _rectified(img: np.ndarray, corners: np.ndarray, size: int = 320) -> np.ndarray:
    dst = np.array([[0, 0], [size - 1, 0], [size - 1, size - 1], [0, size - 1]], np.float32)
    return cv2.warpPerspective(
        img, cv2.getPerspectiveTransform(corners.astype(np.float32), dst), (size, size)
    )


def build(cfg: dict, n_synth: int | None = None) -> list[dict]:
    set_seed(cfg["seed"])
    raw, out, splits_dir = Path(cfg["raw_dir"]), Path(cfg["processed_dir"]), Path(cfg["splits_dir"])
    for sub in ("images", "masks", "labels", "yolo"):
        (out / sub).mkdir(parents=True, exist_ok=True)

    # 1. images réelles
    samples = load_wichtounet(download_wichtounet(raw, cfg["wichtounet"]["git_url"]))
    samples += load_labelme(raw / "own")
    rows, kept = [], []
    for s in samples:
        img = cv2.imread(str(s.path))
        if img is None:
            print(f"! illisible, ignorée : {s.path}")
            continue
        scale = min(1.0, cfg["max_side"] / max(img.shape[:2]))
        if scale < 1:
            img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        corners = [c * scale for c in s.corners]
        _save(out, s.id, img, corners)
        kept.append((s, img, corners))

    # 2. split par groupe, figé dans data/splits/
    sp = cfg["split"]
    split_of = group_split(
        [s.id for s, _, _ in kept],
        [s.group for s, _, _ in kept],
        [s.source for s, _, _ in kept],
        sp["test_ratio"],
        sp["val_ratio"],
        cfg["seed"],
    )
    for s, img, corners in kept:
        rows.append(_row(s.id, s.source, s.group, s.tag, split_of[s.id], corners))
    splits_dir.mkdir(parents=True, exist_ok=True)
    for name in ("train", "val", "test"):
        ids = sorted(i for i, v in split_of.items() if v == name)
        (splits_dir / f"{name}.txt").write_text("\n".join(ids) + "\n")
        groups = {s.group for s, _, _ in kept if split_of[s.id] == name}
        print(f"{name:5s} : {len(ids):4d} images réelles, {len(groups)} groupes")

    # 3. synthétiques (les collages n'utilisent que des grilles du TRAIN)
    real_grids = [_rectified(img, c[0]) for s, img, c in kept if split_of[s.id] == "train" and c]
    rng = np.random.default_rng(cfg["seed"] + 1)
    n = cfg["synthetic"]["n_images"] if n_synth is None else n_synth
    for k in range(n):
        img, corners, style = make_sample(rng, cfg["synthetic"], real_grids)
        sid = f"syn_{k:05d}"
        _save(out, sid, img, corners)
        rows.append(_row(sid, "synthetic", sid, SYNTH_TAG[style], "train", corners))
    print(f"train : + {n} images synthétiques")

    # 4. index + dataset YOLO
    with open(out / "index.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for name in ("train", "val", "test"):
        paths = [str((out / "images" / f"{r['id']}.jpg").resolve()) for r in rows if r["split"] == name]
        (out / "yolo" / f"{name}.txt").write_text("\n".join(paths) + "\n")
    yolo = {"path": str((out / "yolo").resolve()), "train": "train.txt", "val": "val.txt", "test": "test.txt"}
    (out / "yolo" / "data.yaml").write_text(yaml.safe_dump({**yolo, "names": {0: "sudoku"}}, sort_keys=False))
    return rows


def _row(sid, source, group, tag, split, corners) -> dict:
    return {
        "id": sid,
        "source": source,
        "group": group,
        "tag": tag,
        "split": split,
        "n_grids": len(corners),
        "corners": json.dumps([np.round(np.asarray(c, float), 1).tolist() for c in corners]),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Prépare les données de détection (U-Net + YOLO).")
    parser.add_argument("--config", default="data.yaml")
    parser.add_argument("--n-synth", type=int, default=None, help="nombre d'images synthétiques")
    args = parser.parse_args()
    build(load_config(args.config), args.n_synth)


if __name__ == "__main__":
    main()
