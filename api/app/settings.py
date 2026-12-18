"""Réglages de l'API, lus dans les variables d'environnement (voir docker-compose.yml).

La même image Docker tourne en local et sur le cloud : seul l'environnement change.
"""

import os
from dataclasses import dataclass, field
from typing import List


def _list(value: str) -> List[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    # Fichier de config du pipeline (algos par défaut + paramètres), cherché dans configs/.
    pipeline_config: str = field(default_factory=lambda: os.getenv("SUDOKU_PIPELINE_CONFIG", "pipeline.yaml"))
    # Taille maximale d'une image envoyée, en mégaoctets.
    max_upload_mb: float = field(default_factory=lambda: float(os.getenv("SUDOKU_MAX_UPLOAD_MB", "10")))
    # Origines autorisées à appeler l'API depuis un navigateur (le front Next.js).
    cors_origins: List[str] = field(
        default_factory=lambda: _list(os.getenv("SUDOKU_CORS_ORIGINS", "http://localhost:3000"))
    )


def get_settings() -> Settings:
    return Settings()
