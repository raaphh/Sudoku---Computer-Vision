# Sudoku Computer Vision

Détecte toutes les grilles de Sudoku d'une photo ou d'une capture d'écran, lit les
chiffres (imprimés ou manuscrits), résout chaque grille et superpose la solution.
Les grilles invalides sont signalées.

Projet Computer Vision, Epitech 2026-2027.

## Pipeline

```
Image ─► Détection (opencv | unet | yolo) ─► 4 coins par grille
      ─► Rectification (warp + 81 cases)
      ─► Lecture des chiffres (cnn)
      ─► Validation + résolution (constraint_prop) + réparation des erreurs de lecture
      ─► Superposition de la solution
```

La détection a plusieurs algos interchangeables, comparés sur les mêmes données avec
les mêmes métriques (voir [docs/adding-an-algorithm.md](docs/adding-an-algorithm.md)).

## Structure

```
configs/          config YAML (algos par défaut, paramètres, benchmark)
data/             données (non versionnées, sauf les splits)
docs/             architecture, workflow Git, ajout d'un algo
models/           poids entraînés (Git LFS)
notebooks/        exploration, entraînement, évaluation, explicabilité
src/sudoku_cv/
  core/           types, interfaces, registres, config (le contrat commun)
  data/           chargement, annotations, split
  detection/      détecteurs de grilles
  rectification/  remise à plat + découpe
  recognition/    CNN de lecture des chiffres
  solver/         validateur, solveurs, réparation
  rendering/      superposition
  evaluation/     métriques + benchmark
  training/       scripts d'entraînement
  explainability/ Grad-CAM / SHAP
  tracking/       helpers MLflow
  pipeline.py     assemble le tout
api/              API FastAPI + Dockerfile
frontend/         application Next.js
tests/
```

## Démarrage

```bash
python -m venv .venv && source .venv/bin/activate
make install        # package + dépendances
make test
make up             # API (http://localhost:8000/docs) + MLflow (http://localhost:5000)
```

## Reproduire l'entraînement

TODO : commandes d'entraînement de chaque modèle et récupération des données.

## Équipe

| Membre | Rôle |
|---|---|
| Pierre Connes | détection OpenCV, solveur, API, front |
| Louis Hulot | segmentation sémantique (U-Net), dataset |
| Raphael Sillegue | YOLO, CNN de reconnaissance des chiffres |

Détails et parties encore à attribuer : [docs/architecture.md](docs/architecture.md#12-répartition).
