# Architecture du projet

> **Référence : la [note de cadrage](Note%20de%20Cadrage.pdf) fait foi** pour le groupe, les rôles
> et le parcours utilisateur. Les points marqués ❓ restent à décider ensemble (récap en section 15).

## 1. Objectif

Une application qui prend une **photo ou une capture d'écran**, détecte **toutes les grilles
de Sudoku** qu'elle contient, lit les chiffres (imprimés **et** manuscrits), résout chaque
grille et **superpose la solution** sur l'image. Une grille invalide est signalée.

Ce que la consigne impose et qui structure tout le reste :

| Exigence | Réponse dans l'architecture |
|---|---|
| Brique IA en Python, servie par une API | package `sudoku_cv` + API FastAPI |
| API conteneurisée, déployée sur un cloud | image Docker ; ❓ local pour l'instant, cloud à prévoir pour la finale |
| Front libre, qui n'embarque pas le modèle | Next.js, ne parle qu'à l'API |
| Plusieurs approches comparées avec les mêmes métriques | 3 détecteurs interchangeables, benchmark commun |
| Tracking MLflow, explicabilité, split sans fuite | MLflow dans Docker, Grad-CAM / SHAP, split par image source |
| README reproductible, config séparée du code | `configs/*.yaml`, `Makefile`, `set_seed()` |
| L'historique Git sert à noter chacun | une branche par feature, chacun commite son travail |

## 2. Le pipeline

```
Image
  │
  ▼
[1] Détection ────────── opencv | unet | yolo ──────────►  N grilles × 4 coins ordonnés
  │                                                         (vérifiés par core/geometry.py)
  ▼
[2] Rectification ───── partagée ───────────────────────►  grille à plat + 81 cases 28×28
  │                                                         + homographie (gardée pour [5])
  ▼
[3] Lecture des chiffres ── cnn ────────────────────────►  chiffre + confiance + 2e choix par case
  │
  ▼
[4] Validation → résolution → réparation ── constraint_prop ─►  solved | invalid | unsolvable | multiple_solutions
  │
  ▼
[5] Superposition ───── partagée ───────────────────────►  image finale (solution projetée, conflits en rouge)
```

**Principe central :** les 3 détecteurs travaillent différemment, mais ils rendent tous
**la même chose**, 4 coins par grille. Tout ce qui suit est donc partagé, et la comparaison
entre détecteurs est juste.

| Détecteur | Sortie brute | Comment on obtient les 4 coins |
|---|---|---|
| OpenCV contours | contours | seuillage adaptatif → `findContours` → `approxPolyDP` |
| U-Net | masque pixel par pixel | contours du masque → `approxPolyDP` |
| YOLOv8 | boîte englobante | recadrage → affinage des coins dans la boîte (cascade) |

## 3. Les algorithmes

| Étape | Algos | Rôle dans la comparaison |
|---|---|---|
| Détection | `opencv` (baseline sans DL), `unet` (segmentation), `yolo` (détection d'objets) | **comparaison principale** |
| Lecture | `cnn` uniquement : LeNet-5 modernisé (BatchNorm + Dropout) | évalué seul, avec des métriques séparées imprimé / manuscrit |
| Résolution | `constraint_prop` uniquement | ❓ un seul solveur : le résultat est le même pour tous, ce n'est pas la partie notée |

**Réparation des erreurs de lecture :** si la grille lue est invalide ou sans solution, on
remplace les cases où le CNN était le moins sûr par son 2e choix, jusqu'à obtenir une
grille valide avec une solution unique. Le gain se mesure, ce qui fait un bon argument
de soutenance.

## 4. Le contrat commun : `core/`

C'est la partie dont tout le monde dépend. **On la fusionne en premier, et on n'y touche plus sans prévenir le groupe.**

| Fichier | Contenu |
|---|---|
| `types.py` | données échangées : `GridDetection`, `RectifiedGrid`, `CellPrediction`, `SolveResult`, `PipelineResult` ; vérité terrain : `ImageAnnotation`, `GridAnnotation`, `Condition` |
| `interfaces.py` | `GridDetector.detect()`, `DigitClassifier.predict()`, `SudokuSolver.solve()` ; cycle de vie `load()` |
| `registry.py` | registres `DETECTORS`, `CLASSIFIERS`, `SOLVERS` : nom → classe, découverte automatique |
| `errors.py` | `InvalidImageError`, `NoGridFoundError`, `InvalidDetectionError`, `ModelNotLoadedError`… (chacune avec son code HTTP) |
| `geometry.py` | `check_corners()` : forme, convexité, ordre des coins |
| `serialization.py` | `to_jsonable()` pour l'API (sans les images) |
| `config.py` | lecture des YAML, chemins rendus absolus |
| `seed.py` | `set_seed()` pour des entraînements reproductibles |

**Ajouter un algo** = un fichier dans le bon dossier avec `@DETECTORS.register("nom")`.
Il apparaît alors dans le pipeline, le benchmark et l'API sans rien modifier d'autre
(détails dans [adding-an-algorithm.md](adding-an-algorithm.md)).

## 5. Arborescence

```
.
├── AGENTS.md                 règles pour les agents IA (jamais de commit / push)
├── README.md                 lancer le projet, reproduire l'entraînement
├── Makefile                  install / test / api / benchmark / mlflow / up
├── pyproject.toml            dépendances (groupes ml, api, dev) ; Python ≥ 3.10
├── docker-compose.yml        api + mlflow (+ frontend à activer)
├── .gitattributes            poids des modèles via Git LFS
├── configs/
│   ├── pipeline.yaml         algos par défaut + paramètres de chaque algo
│   └── benchmark.yaml        liste des algos à comparer
├── data/                     raw/ et processed/ non versionnés ; splits/ versionné
├── models/                   poids finaux (.pt…) via Git LFS
├── notebooks/                01 exploration → 05 explicabilité
├── docs/                     cette architecture, workflow Git, ajout d'un algo
├── src/sudoku_cv/
│   ├── core/                 le contrat commun (section 4)
│   ├── data/                 chargement, conversion des annotations, split, augmentation
│   ├── detection/            opencv_contours.py · unet_segmentation.py · yolo_detection.py
│   ├── rectification/        warp.py : order_corners, rectify
│   ├── recognition/          cnn.py
│   ├── solver/               validator.py · constraint_prop.py · ocr_repair.py
│   ├── rendering/            overlay.py
│   ├── training/             entraînements (U-Net, YOLO, CNN), tracés dans MLflow
│   ├── evaluation/           metrics.py · benchmark.py
│   ├── explainability/       Grad-CAM / SHAP
│   ├── tracking/             helpers MLflow
│   └── pipeline.py           assemble les étapes, mesure la latence
├── api/                      FastAPI + Dockerfile
├── frontend/                 Next.js (à initialiser)
└── tests/
```

## 6. Les données

- **Sources :** nos propres photos (journaux, livres, grilles manuscrites), des captures
  d'écran d'applis et de sites, et des datasets publics en complément. Pour les chiffres,
  on ajoute MNIST (manuscrit) et des chiffres générés avec plusieurs polices (imprimé).
- **Une seule annotation par grille :** un polygone de 4 coins, plus les chiffres. On en
  dérive automatiquement les boîtes (YOLO), les masques (U-Net) et les coins de référence
  (évaluation).
- **Chaque image est taguée** `screenshot`, `photo_clean`, `photo_hard` ou `handwritten`,
  pour découper les métriques par condition.
- **Split par image source :** les 81 cases d'une grille, et toutes les photos d'une même
  page, restent dans le même split. Les listes `train/val/test` sont figées dans `data/splits/`.
- ❓ Outil d'annotation : Label Studio ou Roboflow.

## 7. Évaluation et comparaison

| Étape | Métriques (identiques pour tous les algos de l'étape) |
|---|---|
| Détection | IoU du polygone, erreur moyenne des coins, précision / rappel par grille, latence |
| Lecture | accuracy, F1 macro, matrice de confusion 10×10, **séparées imprimé / manuscrit** |
| Bout en bout | % de grilles entièrement bien lues, % bien résolues, avec et sans réparation |

- Toutes les métriques sont **découpées par condition** (capture, photo nette, photo difficile, manuscrit).
- `make benchmark` fait tourner chaque algo sur le même jeu de test, **avec un run MLflow par algo**.
- **Explicabilité :** Grad-CAM ou SHAP sur le CNN (le modèle regarde-t-il le chiffre
  ou un reste de trait de grille ?), visualisation des masques U-Net, galerie des cas d'échec.

## 8. API (FastAPI)

| Route | Rôle |
|---|---|
| `GET /health` | état de l'API ✅ |
| `GET /models` | algos disponibles ✅ |
| `POST /solve?detector=&classifier=&solver=` | image → grilles lues, statut, solution, image superposée, latence par étape |
| `POST /solve/grid` | grille 9×9 en JSON → solution (sans vision) |
| `POST /compare` | image → résultat des 3 détecteurs côte à côte |

L'API charge tous les modèles **au démarrage**. Elle traduit les erreurs de `core/errors.py`
en réponses HTTP claires et renvoie la latence de chaque étape (exigé par la consigne).

## 9. Front (Next.js)

| Page | Ce que voit l'utilisateur |
|---|---|
| **Résoudre** | upload ou caméra → image avec la solution superposée ; cases incertaines surlignées ; correction manuelle d'un chiffre puis nouvelle résolution |
| **Comparer** | les 3 détecteurs côte à côte sur la même image, avec leurs latences (page phare de la démo) |
| **Grille** | saisir ou éditer une grille à la main et la faire résoudre |

## 10. Infrastructure

- `docker compose up --build` lance l'**API** (`:8000`, doc Swagger sur `/docs`), **MLflow**
  (`:5001`) et, une fois initialisé, le **front** (`:3000`).
- La config passe par des variables d'environnement : la même image pourra partir sur un cloud.
- ❓ **La consigne exige un déploiement cloud** (« API … déployée sur un cloud », noté au barème).
  Proposition : local pendant le développement, déploiement de la même image avant la finale
  (Render, Railway ou Cloud Run).

## 11. Branches et workflow

```
main        stable, démontrable, protégée ; un tag par jalon
└── develop intégration ; toutes les PR arrivent ici (1 relecture)
    ├── feature/core              ← fusionnée EN PREMIER
    ├── feature/data
    ├── feature/rectification
    ├── feature/detect-opencv
    ├── feature/detect-unet
    ├── feature/detect-yolo
    ├── feature/recog-cnn
    ├── feature/solver
    ├── feature/rendering
    ├── feature/evaluation
    ├── feature/explainability
    ├── feature/api
    ├── feature/frontend
    └── feature/docker
```

- Expériences ponctuelles sur `exp/<sujet>`, avec le lien du run MLflow dans la PR.
- Messages de commit au format `feat(detect-yolo): …`, `fix(solver): …`, `docs: …`.
- **Chacun commite son propre travail** : l'historique sert à la notation.
- Tags : `v0.1-cadrage`, `v1.0-intermediaire`, `v2.0-finale`.

## 12. Répartition

D'après la note de cadrage :

| Membre | Rôle | Branches |
|---|---|---|
| **Pierre Connes** | détection OpenCV, solveur, API, front | `feature/detect-opencv`, `feature/solver`, `feature/api`, `feature/frontend` |
| **Louis Hulot** | segmentation sémantique (U-Net), dataset | `feature/detect-unet`, `feature/data` |
| **Raphael Sillegue** | YOLO, CNN de reconnaissance des chiffres | `feature/detect-yolo`, `feature/recog-cnn` |

**❓ À attribuer** (absent de la note de cadrage) :

| Partie | Branche | Remarque |
|---|---|---|
| Rectification (warp + 81 cases) | `feature/rectification` | **urgent** : tous les détecteurs et le CNN en dépendent |
| Superposition de la solution | `feature/rendering` | exigée par la consigne (« superpose la solution ») |
| Métriques, benchmark, MLflow | `feature/evaluation` | la comparaison des approches est notée |
| Explicabilité (Grad-CAM / SHAP) | `feature/explainability` | notée ; logiquement avec le CNN |
| Docker et déploiement | `feature/docker` | le déploiement cloud est noté |
| Évolutions de `core/` | `feature/core` | `core/` est déjà fait ; toute modification est annoncée au groupe |

Pierre porte déjà quatre parties : il vaut mieux répartir celles-ci entre Louis et Raphael.

Tâches de tout le groupe : collecte et annotation des données, benchmark de bout en bout, slides.

**Ordre de dépendance :** dataset + rectification → (détecteurs ∥ CNN ∥ solveur) →
superposition → API → front. En attendant, l'API et le front peuvent avancer avec de
fausses réponses qui respectent les types de `core/`.

## 13. Jalons

| Date | Objectif |
|---|---|
| **18 déc.** ✅ | note de cadrage rendue ; squelette et `core/` sur `main` ; branches créées |
| **15 janv.** (pitch 2 min) | dataset annoté et splitté ; OpenCV + un CNN + solveur fonctionnent de bout en bout en local |
| **23 janv.** (soutenance intermédiaire) | baseline complète via l'API + front ; MLflow en place ; U-Net et YOLO en v1 |
| **29 janv.** | les 3 détecteurs et le CNN entraînés ; 1er benchmark complet |
| **13 / 20 févr.** (finale) | benchmark final, explicabilité, cas d'échec, déploiement cloud, README reproductible, slides |

## 14. État actuel du squelette

- ✅ **Fait :** `core/` complet et testé (16 tests), le pipeline qui assemble les étapes, la
  boucle du benchmark, `/health` et `/models`, configs, Docker, docs.
- ⬜ **À coder sur les branches :** les 3 détecteurs, le CNN, la rectification
  (dont `order_corners`), le validateur, le solveur, la réparation, la superposition, les
  métriques, le chargement des données, l'entraînement, l'explicabilité, les routes
  `/solve`, `/solve/grid` et `/compare`, le front.

## 15. Décisions à valider ensemble

1. ~~Front~~ → **décidé : Next.js** (note de cadrage).
2. Développement en **Docker local**, puis **déploiement cloud avant la finale** (exigé par la consigne) ?
3. **Un seul solveur** (`constraint_prop`) ?
4. ~~Architecture du CNN~~ → **décidé : LeNet-5** (modernisé, 10 classes dont « vide »).
5. ~~Répartition~~ → **décidée** (note de cadrage) ; reste à attribuer les parties de la section 12.
6. Outil d'annotation : **Label Studio** ou **Roboflow** ?
7. **Python 3.10+** pour tout le monde (avec un venv), et **Git LFS** installé ?
8. Le repo `raaphh/Sudoku---Computer-Vision` est-il bien **celui généré par Epitech** (la consigne l'exige) ?
