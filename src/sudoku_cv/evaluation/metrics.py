"""Métriques communes, identiques pour tous les algos d'une même étape.

Branche : feature/evaluation

Détection (par image, comparée aux coins annotés) :
    - IoU du polygone prédit vs annoté
    - erreur moyenne des coins (px, normalisée par la taille de la grille)
    - précision / rappel par grille (cas multi-grilles)
Reconnaissance (par case) :
    - accuracy, F1 macro, matrice de confusion 10x10
    - tout ça séparé imprimé / manuscrit
Bout en bout (par grille) :
    - % de grilles entièrement bien lues, % de grilles bien résolues
"""

from __future__ import annotations

from sudoku_cv.core.types import GridDetection


def detection_metrics(
    predictions: list[list[GridDetection]], targets: list[list[GridDetection]], iou_threshold: float = 0.8
) -> dict[str, float]:
    raise NotImplementedError("À implémenter sur feature/evaluation")


def recognition_metrics(predictions: list[int], targets: list[int]) -> dict[str, float]:
    raise NotImplementedError("À implémenter sur feature/evaluation")
