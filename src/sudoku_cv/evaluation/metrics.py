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

from typing import Dict, List

from sudoku_cv.core.types import GridDetection


def detection_metrics(predictions: List[List[GridDetection]], targets: List[List[GridDetection]], iou_threshold: float = 0.8) -> Dict[str, float]:
    raise NotImplementedError("À implémenter sur feature/evaluation")


def recognition_metrics(predictions: List[int], targets: List[int]) -> Dict[str, float]:
    raise NotImplementedError("À implémenter sur feature/evaluation")
