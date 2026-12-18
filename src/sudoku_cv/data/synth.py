"""Images synthétiques avec masque exact : complètent ce que les photos publiques n'ont pas
(captures d'écran, plusieurs grilles par image, images sans grille, leurres type tableau
ou mots croisés). Trois styles :
    screen       capture d'écran (thème clair/sombre, grilles droites)
    photo        grille imprimée en perspective, éclairage, flou, bruit, JPEG
    real_collage vraies grilles découpées dans des photos du TRAIN, recollées (jamais val/test)
"""

from __future__ import annotations

import cv2
import numpy as np

FONTS = [
    cv2.FONT_HERSHEY_SIMPLEX,
    cv2.FONT_HERSHEY_DUPLEX,
    cv2.FONT_HERSHEY_COMPLEX,
    cv2.FONT_HERSHEY_TRIPLEX,
    cv2.FONT_HERSHEY_SCRIPT_SIMPLEX,  # proche de l'écriture manuscrite
]
STYLES = ("screen", "photo", "real_collage")


def _color(rng, lo=0, hi=255):
    return tuple(int(v) for v in rng.integers(lo, hi + 1, 3))


def _text(img, text, center, height, color, rng):
    font = FONTS[rng.integers(len(FONTS))]
    scale = cv2.getFontScaleFromHeight(font, max(4, int(height)), 1)
    thick = max(1, int(height / 12 * rng.uniform(0.7, 1.6)))
    (tw, th), _ = cv2.getTextSize(text, font, scale, thick)
    org = (int(center[0] - tw / 2), int(center[1] + th / 2))
    cv2.putText(img, text, org, font, scale, color, thick, cv2.LINE_AA)


def _valid_solution(rng) -> np.ndarray:
    """Grille 9x9 complète et valide (motif de base + permutations qui gardent les règles)."""
    base = np.array([[(3 * (r % 3) + r // 3 + c) % 9 for c in range(9)] for r in range(9)])
    bands, stacks = rng.permutation(3), rng.permutation(3)
    rows = [3 * b + r for b in bands for r in rng.permutation(3)]
    cols = [3 * s + c for s in stacks for c in rng.permutation(3)]
    return rng.permutation(9)[base[rows][:, cols]] + 1


def render_grid(size: int, style: str, rng) -> np.ndarray:
    """Grille 9x9 carrée dont les bords sont le contour extérieur (masque = tout le carré)."""
    if style == "screen" and rng.random() < 0.35:  # thème sombre
        bg, line, ink = _color(rng, 10, 60), _color(rng, 120, 230), _color(rng, 180, 255)
    else:
        bg, line, ink = _color(rng, 205, 255), _color(rng, 0, 90), _color(rng, 0, 90)
    img = np.full((size, size, 3), bg, np.uint8)
    cell = size / 9
    digits = _valid_solution(rng)
    fill = rng.uniform(0.25, 0.6)  # part de cases remplies, comme un vrai Sudoku
    for r in range(9):
        for c in range(9):
            if rng.random() < fill:
                center = ((c + 0.5) * cell, (r + 0.5) * cell)
                _text(img, str(digits[r, c]), center, cell * rng.uniform(0.45, 0.75), ink, rng)
    thin = max(1, int(size * rng.uniform(0.002, 0.006)))
    thick = thin + max(1, int(size * rng.uniform(0.003, 0.012)))
    for k in range(10):
        t = thick if k % 3 == 0 else thin
        p = min(max(round(k * cell), t // 2), size - 1 - t // 2)
        cv2.line(img, (p, 0), (p, size - 1), line, t)
        cv2.line(img, (0, p), (size - 1, p), line, t)
    return img


def _background(h, w, style, rng):
    if style == "screen":
        img = np.full((h, w, 3), _color(rng, 225, 255) if rng.random() < 0.7 else _color(rng), np.uint8)
        for _ in range(rng.integers(1, 5)):  # panneaux / barres d'interface
            x, y = int(rng.integers(0, w)), int(rng.integers(0, h))
            x2, y2 = x + int(rng.integers(40, w)), y + int(rng.integers(20, h // 3))
            cv2.rectangle(img, (x, y), (x2, y2), _color(rng), -1)
        return img
    base = rng.uniform(70, 235) + rng.uniform(-20, 20, 3)  # bureau / papier
    low = rng.normal(0, rng.uniform(5, 35), (rng.integers(2, 8), rng.integers(2, 8), 3))
    img = base + cv2.resize(low.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    return np.clip(img + rng.normal(0, 3, (h, w, 3)), 0, 255).astype(np.uint8)


def _decoy(img, x, y, w, h, rng):
    """Leurre : tableau, mots croisés, petite grille ou bloc de texte (tout sauf un Sudoku 9x9)."""
    ink = _color(rng, 0, 80)
    kind = rng.choice(["table", "crossword", "small", "text"])
    if kind == "text":
        lh = int(rng.integers(8, 22))
        for yy in range(y + lh, y + h, int(lh * 1.4)):
            word = "".join(chr(c) for c in rng.integers(97, 123, max(1, int(w / (lh * 0.55)))))
            cv2.putText(img, word, (x, yy), FONTS[0], cv2.getFontScaleFromHeight(0, lh, 1), ink, 1)
        return
    rows, cols = (int(rng.integers(3, 15)), int(rng.integers(2, 6))) if kind == "table" else (0, 0)
    if kind != "table":
        rows = cols = int(rng.choice([11, 13, 15] if kind == "crossword" else [3, 4, 5, 6, 8]))
        w = h = min(w, h)
    for r in range(rows):
        for c in range(cols):
            x0, y0 = x + int(c * w / cols), y + int(r * h / rows)
            x1, y1 = x + int((c + 1) * w / cols), y + int((r + 1) * h / rows)
            if kind == "crossword" and rng.random() < 0.18:
                cv2.rectangle(img, (x0, y0), (x1, y1), (20, 20, 20), -1)
            elif kind != "crossword" and rng.random() < 0.4:
                _text(
                    img, str(rng.integers(0, 100)), ((x0 + x1) / 2, (y0 + y1) / 2), (y1 - y0) * 0.5, ink, rng
                )
    for r in range(rows + 1):
        cv2.line(img, (x, y + int(r * h / rows)), (x + w, y + int(r * h / rows)), ink, 1)
    for c in range(cols + 1):
        cv2.line(img, (x + int(c * w / cols), y), (x + int(c * w / cols), y + h), ink, 1)


def _photo_effects(img, rng):
    h, w = img.shape[:2]
    gx, gy = np.meshgrid(np.linspace(-1, 1, w), np.linspace(-1, 1, h))
    a = rng.uniform(0, 2 * np.pi)
    light = 1 + rng.uniform(0.05, 0.35) * (np.cos(a) * gx + np.sin(a) * gy)
    out = img.astype(np.float32) * light[..., None] * rng.uniform(0.85, 1.15, 3)
    out = np.clip(out + rng.normal(0, rng.uniform(0, 8), out.shape), 0, 255).astype(np.uint8)
    if rng.random() < 0.6:
        out = cv2.GaussianBlur(out, (3, 3), 0)
    ok, buf = cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, int(rng.integers(35, 90))])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


def _quad(cx, cy, s, style, rng) -> np.ndarray:
    """Coins HG, HD, BD, BG d'une grille de côté s centrée en (cx, cy)."""
    q = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], np.float32) * s / 2
    if style != "screen":
        a = np.deg2rad(rng.uniform(-25, 25))
        rot = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]], np.float32)
        q = q @ rot.T + rng.uniform(-0.12, 0.12, (4, 2)).astype(np.float32) * s
    return q + [cx, cy]


def make_sample(rng, cfg: dict, real_grids: list[np.ndarray]) -> tuple[np.ndarray, list[np.ndarray], str]:
    """Renvoie (image BGR, liste des coins de chaque grille, style)."""
    style = str(rng.choice(STYLES if real_grids else STYLES[:2]))
    lo, hi = cfg["canvas"]
    h, w = int(rng.integers(lo, hi + 1)), int(rng.integers(lo, hi + 1))
    img = _background(h, w, style, rng)
    occupied = np.zeros((h, w), np.uint8)
    quads = []
    n = int(rng.choice(cfg["grids_per_image"]))
    for _ in range(n):
        for _ in range(30):  # placement sans chevauchement
            s = rng.uniform(0.25, 0.8) * min(h, w) / max(1, n) ** 0.6
            q = _quad(rng.uniform(0.6 * s, w - 0.6 * s), rng.uniform(0.6 * s, h - 0.6 * s), s, style, rng)
            area = np.zeros_like(occupied)
            cv2.fillPoly(area, [np.round(q).astype(np.int32)], 255)
            inside = (q >= 0).all() and (q[:, 0] < w).all() and (q[:, 1] < h).all()
            if inside and not (cv2.dilate(area, np.ones((9, 9), np.uint8)) & occupied).any():
                break
        else:
            continue
        size = int(np.clip(s, 90, 700))
        if style == "real_collage":
            grid = cv2.resize(real_grids[rng.integers(len(real_grids))], (size, size))
        else:
            grid = render_grid(size, style, rng)
        src = np.array([[0, 0], [size - 1, 0], [size - 1, size - 1], [0, size - 1]], np.float32)
        warped = cv2.warpPerspective(grid, cv2.getPerspectiveTransform(src, q.astype(np.float32)), (w, h))
        img[area > 0] = warped[area > 0]
        occupied |= area
        quads.append(q)
    occupied = cv2.dilate(occupied, np.ones((15, 15), np.uint8))
    for _ in range(int(rng.integers(1, 7))):
        bw, bh = int(rng.integers(w // 8, w // 2)), int(rng.integers(h // 10, h // 2))
        x, y = int(rng.integers(0, w - bw)), int(rng.integers(0, h - bh))
        if not occupied[y : y + bh, x : x + bw].any():
            _decoy(img, x, y, bw, bh, rng)
            occupied[y : y + bh, x : x + bw] = 255  # pas de leurres empilés
    if style != "screen":
        img = _photo_effects(img, rng)
    return img, quads, style
