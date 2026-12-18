# Ajouter un algorithme

Tous les algos d'une même étape respectent la même interface : on peut les
remplacer, les tester et les comparer sans toucher au reste du code.

| Étape | Dossier | Interface | Registre | Méthode |
|---|---|---|---|---|
| Détection de grille | `src/sudoku_cv/detection/` | `GridDetector` | `DETECTORS` | `detect(image) -> list[GridDetection]` |
| Lecture des chiffres | `src/sudoku_cv/recognition/` | `DigitClassifier` | `CLASSIFIERS` | `predict(cells) -> list[CellPrediction]` |
| Résolution | `src/sudoku_cv/solver/` | `SudokuSolver` | `SOLVERS` | `solve(grid) -> SolveResult` |

## En 4 étapes

1. **Créer un fichier** dans le bon dossier, ex. `src/sudoku_cv/detection/hough_lines.py` :

   ```python
   from sudoku_cv.core.interfaces import GridDetector
   from sudoku_cv.core.registry import DETECTORS


   @DETECTORS.register("hough")
   class HoughLinesDetector(GridDetector):
       def detect(self, image):
           threshold = self.params.get("threshold", 100)  # paramètres venant de la config
           ...
   ```

   Le fichier est découvert automatiquement : rien à importer ailleurs.

   Si l'algo a des **poids** (U-Net, YOLO, CNN), les charger dans `_load()`, pas dans
   `__init__` ni dans `detect` : l'API appelle `load()` une seule fois au démarrage.

   ```python
       def _load(self):
           self.model = torch.load(self.params["weights"])  # chemin déjà absolu (config)
   ```

2. **Ajouter ses paramètres** dans `configs/pipeline.yaml` (section `params`) et
   une ligne dans `configs/benchmark.yaml` pour l'inclure dans la comparaison.

3. **Tester** : `pytest`, puis l'essayer dans le pipeline complet :
   `SudokuPipeline.from_names(detector="hough", classifier="cnn", solver="constraint_prop")`
   ou via l'API : `POST /solve?detector=hough`.

4. **Comparer** : `make benchmark`, puis ouvrir MLflow (http://localhost:5001),
   expérience `benchmark-detection`.

## Règles

- Un détecteur renvoie **toujours des coins** (haut-gauche, haut-droit, bas-droit,
  bas-gauche), même s'il travaille avec des boîtes ou des masques : c'est ce qui
  rend la comparaison juste et permet de réutiliser rectification et superposition.
- Les paramètres et chemins de poids viennent de la config, jamais en dur.
- En cas d'échec, lever une erreur de `core/errors.py` (`InvalidImageError`…), jamais
  une `Exception` générique : l'API sait la traduire en réponse claire.
- Les données annotées utilisent `ImageAnnotation` / `GridAnnotation` (`core/types.py`),
  et chaque script d'entraînement commence par `set_seed()`.
- Le pipeline vérifie les coins de chaque détection (`core/geometry.py`) : un détecteur
  qui les rend dans le désordre lève `InvalidDetectionError`.
- Un algo entraînable logge chaque entraînement dans MLflow (paramètres, métriques,
  courbes, poids) et dépose ses poids finaux dans `models/<nom>/`.
