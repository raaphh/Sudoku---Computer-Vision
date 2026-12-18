"""Détecteur 1 : vision classique par contours (OpenCV). Baseline, sans apprentissage.

Branche : feature/detect-opencv
"""

from __future__ import annotations

from typing import List

from sudoku_cv.core.interfaces import GridDetector
from sudoku_cv.core.registry import DETECTORS
from sudoku_cv.core.types import GridDetection, Image


@DETECTORS.register("opencv")
class OpenCVContourDetector(GridDetector):
    """Seuillage adaptatif -> findContours -> approxPolyDP -> quadrilatères.

    Paramètres (configs/detectors/opencv.yaml) : taille du bloc de seuillage,
    aire minimale d'une grille, tolérance de approxPolyDP…
    Doit renvoyer TOUTES les grilles (pas seulement la plus grande).
    """

    def detect(self, image: Image) -> List[GridDetection]:
        raise NotImplementedError("À implémenter sur feature/detect-opencv")
