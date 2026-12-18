"""Sources d'images réelles annotées : photos wichtounet et nos photos LabelMe."""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from sudoku_cv.rectification import order_corners


@dataclass
class RawSample:
    id: str
    path: Path
    corners: list[np.ndarray]  # une entrée (4, 2) par grille, ordre HG, HD, BD, BG
    source: str
    group: str  # les images d'un même groupe restent dans le même split
    tag: str  # screenshot | photo_clean | photo_hard | handwritten


def download_wichtounet(raw_dir: Path, git_url: str) -> Path:
    dest = raw_dir / "wichtounet"
    if not (dest / "outlines_sorted.csv").exists():
        subprocess.run(["git", "clone", "--depth", "1", git_url, str(dest)], check=True)
        shutil.rmtree(dest / ".git", ignore_errors=True)
    return dest


def _puzzle_key(dat_file: Path) -> str:
    """Le .dat liste les 81 chiffres : mêmes chiffres = même puzzle re-photographié."""
    digits = " ".join(dat_file.read_text().splitlines()[2:]).split()
    return hashlib.md5(" ".join(digits).encode()).hexdigest()[:10]


def load_wichtounet(root: Path) -> list[RawSample]:
    samples = []
    with open(root / "outlines_sorted.csv") as f:
        for row in csv.DictReader(f):
            rel = row["filepath"].removeprefix("./")
            pts = np.array([[float(row[f"p{i}_x"]), float(row[f"p{i}_y"])] for i in range(1, 5)])
            stem = Path(rel).stem
            samples.append(
                RawSample(
                    id=f"wt_{stem}",
                    path=root / rel,
                    corners=[order_corners(pts)],
                    source="wichtounet",
                    group="wt_" + _puzzle_key(root / rel.replace(".jpg", ".dat")),
                    tag="photo_clean",
                )
            )
    return samples


def load_labelme(root: Path) -> list[RawSample]:
    """Nos photos : data/raw/own/<session>/<image> + <image>.json (LabelMe, polygones de 4 points,
    label "grid"). Une session entière reste dans un seul split. Tag optionnel via les flags
    LabelMe (screenshot, photo_clean, photo_hard, handwritten)."""
    samples = []
    for js in sorted(root.rglob("*.json")) if root.exists() else []:
        ann = json.loads(js.read_text())
        corners = [
            order_corners(np.array(s["points"], float))
            for s in ann.get("shapes", [])
            if s.get("label") == "grid" and len(s["points"]) == 4
        ]
        session = js.parent.relative_to(root).as_posix().replace("/", "_") or "root"
        flags = [k for k, v in ann.get("flags", {}).items() if v]
        samples.append(
            RawSample(
                id=f"own_{session}_{js.stem}",
                path=js.parent / ann["imagePath"],
                corners=corners,
                source="own",
                group=f"own_{session}",
                tag=flags[0] if flags else "photo_hard",
            )
        )
    return samples
