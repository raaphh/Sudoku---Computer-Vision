"""Solveurs de Sudoku. Chaque fichier de ce dossier est découvert automatiquement.

validator.py et ocr_repair.py sont des outils partagés, pas des solveurs.
"""

from sudoku_cv.core.registry import import_submodules

import_submodules(__name__)
