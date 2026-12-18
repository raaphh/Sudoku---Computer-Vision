# Données

- `raw/` : photos et captures d'écran d'origine + export des annotations (non versionné).
- `processed/` : données dérivées (boîtes YOLO, masques U-Net, cases 28x28) (non versionné).
- `splits/` : listes `train.txt`, `val.txt`, `test.txt`, **versionnées**.

Règles :
- Annotation unique : un polygone de 4 coins par grille.
- Split **par image source** : les 81 cases d'une grille restent dans le même split.
- Chaque image est taguée par condition : `screenshot`, `photo_clean`, `photo_hard`, `handwritten`.

TODO (feature/data) : où récupérer les données et comment régénérer `processed/`.
