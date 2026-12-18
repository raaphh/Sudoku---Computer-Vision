"""Dataset PyTorch pour le U-Net (dépendances : extra `ml`).

    from sudoku_cv.data.unet_dataset import UNetDataset, train_loader
    loader = train_loader()           # mélange réel / synthétique selon configs/data.yaml
    val = UNetDataset("val")          # photos réelles uniquement

Chaque élément : image (3, S, S) normalisée ImageNet, masque (1, S, S) dans {0, 1}.
Letterbox (redimension + padding) pour ne pas déformer la grille.
"""

from __future__ import annotations

import csv
from pathlib import Path

import albumentations as A
import cv2
import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler

from sudoku_cv.core.config import load_config

MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


def transforms(size: int, train: bool) -> A.Compose:
    ops = [
        A.LongestMaxSize(max_size=size),
        A.PadIfNeeded(size, size, border_mode=cv2.BORDER_CONSTANT, fill=0, fill_mask=0),
    ]
    if train:  # ce qui change entre deux photos d'une même page
        ops += [
            A.Perspective(scale=(0.02, 0.08), p=0.5),
            A.Affine(scale=(0.7, 1.2), translate_percent=(-0.1, 0.1), rotate=(-20, 20), p=0.7),
            A.RandomBrightnessContrast(0.3, 0.3, p=0.6),
            A.HueSaturationValue(10, 25, 20, p=0.4),
            A.OneOf([A.GaussianBlur(blur_limit=(3, 5)), A.MotionBlur(blur_limit=(3, 7))], p=0.3),
            A.GaussNoise(std_range=(0.02, 0.08), p=0.3),
            A.ImageCompression(quality_range=(40, 95), p=0.3),
            A.RandomShadow(p=0.2),
        ]
    return A.Compose(ops + [A.Normalize(mean=MEAN, std=STD)])


class UNetDataset(Dataset):
    def __init__(self, split: str, with_synthetic: bool = True, config: str = "data.yaml"):
        cfg = load_config(config)
        self.root = Path(cfg["processed_dir"])
        with open(self.root / "index.csv") as f:
            self.rows = [
                r
                for r in csv.DictReader(f)
                if r["split"] == split and (with_synthetic or r["source"] != "synthetic")
            ]
        self.tf = transforms(cfg["unet"]["img_size"], train=split == "train")

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, i: int):
        sid = self.rows[i]["id"]
        img = cv2.cvtColor(cv2.imread(str(self.root / "images" / f"{sid}.jpg")), cv2.COLOR_BGR2RGB)
        mask = (cv2.imread(str(self.root / "masks" / f"{sid}.png"), cv2.IMREAD_GRAYSCALE) > 127).astype(
            np.uint8
        )
        out = self.tf(image=img, mask=mask)
        return torch.from_numpy(out["image"].transpose(2, 0, 1).copy()), torch.from_numpy(
            out["mask"][None]
        ).float()


def train_loader(config: str = "data.yaml", num_workers: int = 2) -> DataLoader:
    """synthetic_share (configs/data.yaml) = part moyenne d'images synthétiques par batch."""
    cfg = load_config(config)["unet"]
    share = cfg["synthetic_share"]
    ds = UNetDataset("train", with_synthetic=share != 0, config=config)
    kwargs = {"batch_size": cfg["batch_size"], "num_workers": num_workers, "drop_last": True}
    is_syn = np.array([r["source"] == "synthetic" for r in ds.rows])
    if share in (None, 0) or is_syn.all() or not is_syn.any():
        return DataLoader(ds, shuffle=True, **kwargs)
    weights = np.where(is_syn, share / is_syn.sum(), (1 - share) / (~is_syn).sum())
    return DataLoader(ds, sampler=WeightedRandomSampler(weights.tolist(), len(ds)), **kwargs)
