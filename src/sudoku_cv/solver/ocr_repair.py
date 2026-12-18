"""Réparation des erreurs de lecture grâce aux confiances du classifieur.

Quand la grille lue est invalide (doublon) ou sans solution, c'est souvent qu'un
chiffre a été mal lu par le CNN. On essaie alors de remplacer les cases où le CNN
était le moins sûr par ses choix suivants (CellPrediction.ranking), en commençant
par les corrections les plus probables, jusqu'à obtenir une grille valide avec une
solution UNIQUE.

On n'accepte qu'une solution unique : une correction qui donne plusieurs solutions
n'est pas assez sûre pour être proposée à l'utilisateur.

Branche : feature/solver
"""

from __future__ import annotations

import itertools
import math
from typing import List, Optional, Tuple

from sudoku_cv.core.interfaces import SudokuSolver
from sudoku_cv.core.types import CellPrediction, Grid, SolveResult, SolveStatus

from .validator import check_shape, validate

# (ligne, colonne, ancien chiffre, nouveau chiffre)
Change = Tuple[int, int, int, int]

_EPS = 1e-6


def _alternatives(prediction: CellPrediction, current: int, max_alternatives: int) -> List[Tuple[int, float]]:
    """Les choix suivants du classifieur pour une case, sans le chiffre actuel."""
    return [(d, p) for d, p in prediction.ranking if d != current][:max_alternatives]


def repair(
    grid: Grid,
    predictions: List[CellPrediction],
    solver: SudokuSolver,
    max_cells: int = 3,
    max_suspects: int = 8,
    max_alternatives: int = 2,
) -> Optional[Tuple[Grid, SolveResult, List[Change]]]:
    """Cherche la correction la plus probable qui rend la grille valide et à solution unique.

    grid            grille lue (0 = vide), telle que construite par le pipeline
    predictions     les 81 prédictions du classifieur, ligne par ligne
    max_cells       nombre maximal de cases modifiées en même temps
    max_suspects    on ne touche qu'aux cases remplies les moins sûres (les N premières)
    max_alternatives nombre de choix suivants essayés par case

    Renvoie (grille corrigée, résultat SOLVED, cases modifiées), ou None si rien ne marche.
    Les cases lues comme vides ne sont jamais remplies : on ne corrige que des chiffres lus.
    """
    check_shape(grid)
    if len(predictions) != 81:
        raise ValueError(f"81 prédictions attendues, {len(predictions)} reçues")

    # Cases remplies, de la moins sûre à la plus sûre.
    filled = [(r, c) for r in range(9) for c in range(9) if grid[r][c]]
    suspects = sorted(filled, key=lambda rc: predictions[rc[0] * 9 + rc[1]].confidence)[:max_suspects]

    for k in range(1, max_cells + 1):
        # Toutes les corrections de k cases, triées de la plus probable à la moins probable.
        # Score = somme des log(p(nouveau) / p(actuel)) : plus il est haut, plus c'est crédible.
        options: List[Tuple[float, List[Change]]] = []
        for cells in itertools.combinations(suspects, k):
            per_cell = []
            for r, c in cells:
                prediction = predictions[r * 9 + c]
                current = grid[r][c]
                alts = _alternatives(prediction, current, max_alternatives)
                per_cell.append([(r, c, current, d, p, prediction.confidence) for d, p in alts])
            for combo in itertools.product(*per_cell):
                score = sum(math.log((p + _EPS) / (conf + _EPS)) for *_, p, conf in combo)
                options.append((score, [(r, c, old, new) for r, c, old, new, _, _ in combo]))
        options.sort(key=lambda option: option[0], reverse=True)

        for _, changes in options:
            candidate = [row[:] for row in grid]
            for r, c, _, new in changes:
                candidate[r][c] = new
            if not validate(candidate).is_valid:
                continue
            result = solver.solve(candidate)
            if result.status == SolveStatus.SOLVED:
                return candidate, result, changes
    return None
