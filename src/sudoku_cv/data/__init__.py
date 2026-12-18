"""Données : téléchargement, conversion des annotations, split, augmentation.

Une seule annotation par grille (4 coins) d'où `make data` dérive :
    - data/processed/masks/<id>.png   masques pour U-Net (255 = grille)
    - data/processed/labels/<id>.txt  boîtes au format YOLO (classe 0)
    - data/processed/index.csv        coins, source, groupe, tag, split de chaque image
    - data/splits/{train,val,test}.txt  ids des images réelles (versionnés)
Le split est fait PAR GROUPE (même puzzle / même session photo) : pas de fuite.
Les images synthétiques vont uniquement en train.
"""
