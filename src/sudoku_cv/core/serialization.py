"""Conversion des types du projet en JSON (réponses de l'API, logs MLflow).

    from sudoku_cv.core.serialization import to_jsonable
    return to_jsonable(pipeline_result)

Les champs marqués NO_JSON (images, masques) sont ignorés : l'API renvoie
l'image superposée à part (encodée en base64 ou en fichier).
"""

from __future__ import annotations

import dataclasses
from enum import Enum
from typing import Any

import numpy as np


def to_jsonable(obj: Any) -> Any:
    """Convertit récursivement dataclasses, tableaux numpy, enums et tuples en types JSON."""
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {
            f.name: to_jsonable(getattr(obj, f.name))
            for f in dataclasses.fields(obj)
            if f.metadata.get("json", True)
        }
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, np.generic):  # np.float32, np.int64…
        return obj.item()
    if isinstance(obj, dict):
        return {str(k): to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_jsonable(v) for v in obj]
    return obj
