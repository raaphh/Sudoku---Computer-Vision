"""Split train / val / test par groupe (aucun groupe à cheval sur deux splits)."""

from __future__ import annotations

from collections import defaultdict

import numpy as np


def group_split(
    ids: list[str], groups: list[str], sources: list[str], test_ratio: float, val_ratio: float, seed: int
) -> dict[str, str]:
    """Renvoie {id: "train" | "val" | "test"}. Fait source par source, pour que chaque split
    contienne chaque type d'image ; les groupes entiers sont déplacés."""
    rng = np.random.default_rng(seed)
    members: dict[str, list[str]] = defaultdict(list)
    source_groups: dict[str, list[str]] = defaultdict(list)
    for i, g, s in zip(ids, groups, sources):
        if g not in members:
            source_groups[s].append(g)
        members[g].append(i)

    split_of_group: dict[str, str] = {}
    for _, gs in sorted(source_groups.items()):
        gs = sorted(gs)
        rng.shuffle(gs)
        total = sum(len(members[g]) for g in gs)
        n_test = round(total * test_ratio)
        n_val = round((total - n_test) * val_ratio)
        filled = {"test": 0, "val": 0}
        for g in gs:
            name = "test" if filled["test"] < n_test else "val" if filled["val"] < n_val else "train"
            split_of_group[g] = name
            if name in filled:
                filled[name] += len(members[g])
    return {i: split_of_group[g] for i, g in zip(ids, groups)}
