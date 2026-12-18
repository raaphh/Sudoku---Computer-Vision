"""Détecteur 2 : segmentation sémantique (U-Net) du masque de la grille.

Branche : feature/detect-unet
Entraînement : sudoku_cv/training/ (tracé dans MLflow), poids dans models/.
"""

from __future__ import annotations

from typing import List

from sudoku_cv.core.interfaces import GridDetector
from sudoku_cv.core.registry import DETECTORS
from sudoku_cv.core.types import GridDetection, Image


@DETECTORS.register("unet")
class UNetSegmentationDetector(GridDetector):
    """U-Net -> masque binaire -> composantes connexes -> approxPolyDP -> 4 coins par grille.

    Paramètres : chemin des poids, taille d'entrée, seuil du masque.
    Remplir GridDetection.mask pour la visualisation / l'explicabilité.
    """

    def detect(self, image: Image) -> List[GridDetection]:
        raise NotImplementedError("À implémenter sur feature/detect-unet")
