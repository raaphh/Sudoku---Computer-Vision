# Données

- `raw/` : photos et captures d'écran d'origine + export des annotations (non versionné).
- `processed/` : données dérivées (boîtes YOLO, masques U-Net, cases 28x28) (non versionné).
- `splits/` : listes `train.txt`, `val.txt`, `test.txt`, **versionnées**.

Règles :
- Annotation unique : un polygone de 4 coins par grille.
- Split **par image source** : les 81 cases d'une grille restent dans le même split.
- Chaque image est taguée par condition : `screenshot`, `photo_clean`, `photo_hard`, `handwritten`.

## Générer les données : `make data`

Télécharge les 202 photos publiques [wichtounet/sudoku_dataset](https://github.com/wichtounet/sudoku_dataset)
(4 coins annotés par grille), ajoute nos photos LabelMe de `raw/own/<session>/` s'il y en a,
génère 400 images synthétiques (train uniquement) et écrit dans `processed/` les images,
les masques U-Net, les boîtes YOLO (`processed/yolo/data.yaml`) et `index.csv`.
Réglages : `configs/data.yaml`.

Attention : ces 202 photos ne montrent que 79 puzzles différents (même page photographiée
jusqu'à 17 fois), et leur split officiel mélange les mêmes puzzles entre train et test.
On découpe donc par puzzle : 136 / 26 / 40 photos réelles en train / val / test.
