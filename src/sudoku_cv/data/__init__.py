"""Données : chargement, conversion des annotations, split, augmentation.

Une seule annotation par grille (polygone de 4 coins, ex. export Label Studio)
d'où on dérive automatiquement :
    - les boîtes pour YOLO
    - les masques pour U-Net
    - les coins de référence pour évaluer les 3 détecteurs
Le split train/val/test est fait PAR IMAGE SOURCE (pas de fuite) et figé dans data/splits/.

Branche : feature/data
"""
