"""Solveur : Propagation de contraintes (candidats) + retour arrière sur la case la plus contrainte.

Branche : feature/solver
"""

from __future__ import annotations

from sudoku_cv.core.interfaces import SudokuSolver
from sudoku_cv.core.registry import SOLVERS
from sudoku_cv.core.types import Grid, SolveResult


@SOLVERS.register("constraint_prop")
class ConstraintPropagationSolver(SudokuSolver):
    """Doit distinguer SOLVED, UNSOLVABLE et MULTIPLE_SOLUTIONS ; remplir stats (nœuds explorés…)."""

    def solve(self, grid: Grid) -> SolveResult:
        raise NotImplementedError("À implémenter sur feature/solver")
