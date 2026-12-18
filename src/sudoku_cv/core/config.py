"""Chargement de la configuration YAML (la config reste séparée du code).

Les chemins de fichiers de la config (poids, splits…) sont écrits relativement à
la racine du projet. `load_config` les convertit en chemins absolus : ils
fonctionnent donc pareil depuis un notebook, un script, les tests ou Docker.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Union

import yaml

from .errors import ConfigError

# Racine du projet : déduite de l'emplacement du code (install en mode -e),
# ou imposée par SUDOKU_PROJECT_ROOT quand le package est installé ailleurs
# (dans Docker il est dans site-packages, alors que configs/ est dans /app).
PROJECT_ROOT = Path(
    os.environ.get("SUDOKU_PROJECT_ROOT") or Path(__file__).resolve().parents[3]
).resolve()
CONFIG_DIR = PROJECT_ROOT / "configs"

# Clés dont la valeur est un chemin à résoudre depuis la racine du projet.
PATH_KEYS = {"weights", "test_split"}
PATH_SUFFIXES = ("_path", "_dir", "_file")


def resolve_path(path: Union[str, Path]) -> Path:
    """Chemin relatif -> chemin absolu depuis la racine du projet."""
    path = Path(path)
    return path if path.is_absolute() else PROJECT_ROOT / path


def _is_path_key(key: str) -> bool:
    return key in PATH_KEYS or key.endswith(PATH_SUFFIXES)


def _resolve_paths(node: Any) -> Any:
    if isinstance(node, dict):
        return {
            k: str(resolve_path(v)) if _is_path_key(str(k)) and isinstance(v, str) else _resolve_paths(v)
            for k, v in node.items()
        }
    if isinstance(node, list):
        return [_resolve_paths(v) for v in node]
    return node


def load_config(path: Union[str, Path], resolve_paths: bool = True) -> Dict[str, Any]:
    """Charge un fichier YAML. Un nom seul (ex. "pipeline.yaml") est cherché dans configs/."""
    path = Path(path)
    if not path.is_absolute() and not path.exists():
        path = CONFIG_DIR / path
    if not path.exists():
        raise ConfigError(f"Fichier de configuration introuvable : {path}")
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    return _resolve_paths(cfg) if resolve_paths else cfg
