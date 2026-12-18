"""Graine aléatoire commune, pour des entraînements et des splits reproductibles.

À appeler au tout début de chaque script d'entraînement ou de split :
    from sudoku_cv.core.seed import set_seed
    set_seed(42)
La graine utilisée doit aussi être loggée dans MLflow avec les autres paramètres.
"""

from __future__ import annotations

import os
import random

import numpy as np

DEFAULT_SEED = 42


def set_seed(seed: int = DEFAULT_SEED, deterministic: bool = False) -> int:
    """Fixe la graine de random, numpy et PyTorch (s'il est installé).

    deterministic=True force aussi les algorithmes déterministes de cuDNN :
    résultats identiques au bit près, mais entraînement plus lent.
    """
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch
    except ImportError:
        return seed
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    if deterministic:
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
    return seed
