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
make up             # API (http://localhost:8000/docs) + MLflow (http://localhost:5001) + front (http://localhost:3000)
```

## API

Documentation interactive : http://localhost:8000/docs (lancer avec `make api` ou `make up`).

| Route | Rôle |
|---|---|
| `GET /health` | état de l'API |
| `GET /models` | algos disponibles et ceux utilisés par défaut |
| `POST /solve` | image → grilles lues, statut, solution, image superposée, latence par étape |
| `POST /solve/grid` | grille 9×9 en JSON → solution (sans vision) |
| `POST /compare` | image → résultat de chaque détecteur côte à côte |

```bash
curl -F "file=@grille.jpg" "http://localhost:8000/solve?detector=opencv"
curl -H "Content-Type: application/json" -d '{"grid": [[5,3,0,0,7,0,0,0,0], ...]}' http://localhost:8000/solve/grid
```

Les erreurs ont toutes la forme `{"error": "...", "message": "..."}` : 400 image ou algo invalide,
413 image trop lourde, 422 aucune grille trouvée, 501 étape pas encore codée, 503 modèle indisponible.
Réglages par variables d'environnement : `SUDOKU_PIPELINE_CONFIG`, `SUDOKU_MAX_UPLOAD_MB`, `SUDOKU_CORS_ORIGINS`.

## Reproduire l'entraînement

TODO : commandes d'entraînement de chaque modèle et récupération des données.

## Équipe

| Membre | Rôle |
|---|---|
| Pierre Connes | détection OpenCV, solveur, API, front |
| Louis Hulot | segmentation sémantique (U-Net), dataset |
| Raphael Sillegue | YOLO, CNN de reconnaissance des chiffres |

Détails et parties encore à attribuer : [docs/architecture.md](docs/architecture.md#12-répartition).
