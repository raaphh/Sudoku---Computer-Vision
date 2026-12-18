"""Détecteur 3 : détection d'objets (YOLOv8) puis affinage des coins.

Branche : feature/detect-yolo
Entraînement : sudoku_cv/training/ (tracé dans MLflow), poids dans models/.
"""

from __future__ import annotations

from typing import List

from sudoku_cv.core.interfaces import GridDetector
from sudoku_cv.core.registry import DETECTORS
from sudoku_cv.core.types import GridDetection, Image


@DETECTORS.register("yolo")
class YoloDetector(GridDetector):
    """YOLO -> boîtes englobantes -> recadrage -> affinage des 4 coins dans la boîte.

    YOLO ne donne qu'un rectangle : l'affinage (contours OpenCV dans le recadrage)
    est nécessaire pour obtenir les coins et rester comparable aux autres détecteurs.
    Remplir GridDetection.bbox.
    """

    def detect(self, image: Image) -> List[GridDetection]:
        raise NotImplementedError("À implémenter sur feature/detect-yolo")
