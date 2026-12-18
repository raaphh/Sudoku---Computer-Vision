"""Validation d'une grille lue AVANT résolution (partagé par tous les solveurs).

Une grille est invalide si un même chiffre apparaît deux fois dans une ligne,
une colonne ou un carré 3x3. Les cases en conflit sont renvoyées pour être
surlignées dans le front.

Branche : feature/solver
"""

from __future__ import annotations

from typing import List, Set, Tuple

from sudoku_cv.core.types import Grid, ValidationResult

Cell = Tuple[int, int]


def check_shape(grid: Grid) -> None:
    """Lève ValueError si la grille n'est pas 9x9 avec des entiers de 0 à 9.

    Une forme incorrecte est un bug dans le code appelant, pas une grille mal lue :
    on lève une erreur plutôt que de renvoyer « invalide ».
    """
    if len(grid) != 9 or any(len(row) != 9 for row in grid):
        raise ValueError("La grille doit faire 9x9")
    for row in grid:
        for value in row:
            if not isinstance(value, int) or not 0 <= value <= 9:
                raise ValueError(f"Valeur invalide dans la grille : {value!r} (attendu 0..9)")


def _units() -> List[List[Cell]]:
    """Les 27 unités du Sudoku : 9 lignes, 9 colonnes, 9 carrés."""
    rows = [[(r, c) for c in range(9)] for r in range(9)]
    cols = [[(r, c) for r in range(9)] for c in range(9)]
    boxes = [
        [(br + r, bc + c) for r in range(3) for c in range(3)]
        for br in range(0, 9, 3)
        for bc in range(0, 9, 3)
    ]
    return rows + cols + boxes


UNITS = _units()


def validate(grid: Grid) -> ValidationResult:
    """Vérifie la forme 9x9, les valeurs 0..9 et l'absence de doublons
    dans chaque ligne, colonne et carré 3x3. Renvoie les cases en conflit."""
    check_shape(grid)
    conflicts: Set[Cell] = set()
    for unit in UNITS:
        seen = {}
        for r, c in unit:
            digit = grid[r][c]
            if digit == 0:
                continue
            if digit in seen:
                conflicts.add(seen[digit])
                conflicts.add((r, c))
            else:
                seen[digit] = (r, c)
    return ValidationResult(is_valid=not conflicts, conflicts=sorted(conflicts))
