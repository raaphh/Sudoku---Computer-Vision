"""Classifieur de chiffres : CNN de type LeNet-5 modernisé.

Architecture prévue (environ 100 000 paramètres) :
    Conv 32 + BN + ReLU -> Conv 32 + BN + ReLU -> MaxPool -> Dropout 0.25
    Conv 64 + BN + ReLU -> Conv 64 + BN + ReLU -> MaxPool -> Dropout 0.25
    Dense 128 + ReLU -> Dropout 0.5 -> Dense 10 (0 = vide, 1..9)

Points d'attention :
    - entraîner sur des cases passées par NOTRE rectification (même prétraitement qu'en production) ;
    - cases vides sous-échantillonnées ou perte pondérée (environ 50 vides sur 81) ;
    - confiances calibrées (temperature scaling) : la réparation des erreurs de lecture s'en sert.

Entraîné sur un mélange de MNIST (manuscrit), de chiffres imprimés générés avec
plusieurs polices, et des vraies cases extraites de nos photos.

Branche : feature/recog-cnn
"""

from __future__ import annotations

from typing import List

from sudoku_cv.core.interfaces import DigitClassifier
from sudoku_cv.core.registry import CLASSIFIERS
from sudoku_cv.core.types import CellPrediction, Image


@CLASSIFIERS.register("cnn")
class CNNClassifier(DigitClassifier):
    """Entrée : cases 28x28 en niveaux de gris. Sortie : 0 (vide) ou 1..9 + classement complet.

    Paramètres (configs/pipeline.yaml) : weights.
    Charger les poids dans _load(), pas dans predict().
    """

    def predict(self, cells: List[Image]) -> List[CellPrediction]:
        raise NotImplementedError("À implémenter sur feature/recog-cnn")
