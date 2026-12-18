"""Solveur : propagation de contraintes + retour arrière sur la case la plus contrainte.

Principe :
1. Pour chaque case vide, les candidats sont les chiffres absents de sa ligne,
   de sa colonne et de son carré (stockés en masques de bits pour aller vite).
2. Propagation : toute case avec un seul candidat est remplie, et on recommence
   tant que ça avance. Une case sans aucun candidat = impasse.
3. S'il reste des cases vides, on choisit celle qui a le MOINS de candidats
   (heuristique MRV) et on essaie chacun d'eux, avec retour arrière.

On cherche jusqu'à 2 solutions : c'est ce qui permet de distinguer une grille à
solution unique (SOLVED) d'une grille à plusieurs solutions (MULTIPLE_SOLUTIONS).

Branche : feature/solver
"""

from __future__ import annotations

from typing import List, Optional

from sudoku_cv.core.interfaces import SudokuSolver
from sudoku_cv.core.registry import SOLVERS
from sudoku_cv.core.types import Grid, SolveResult, SolveStatus

ALL_DIGITS = 0b1111111110  # bits 1 à 9


def _bit(digit: int) -> int:
    return 1 << digit


def _box(r: int, c: int) -> int:
    return (r // 3) * 3 + c // 3


def _digits(mask: int) -> List[int]:
    return [d for d in range(1, 10) if mask & _bit(d)]


class _State:
    """Grille en cours + chiffres déjà utilisés par ligne, colonne et carré."""

    __slots__ = ("values", "rows", "cols", "boxes")

    def __init__(self, values: List[int], rows: List[int], cols: List[int], boxes: List[int]) -> None:
        self.values = values  # 81 cases, ligne par ligne, 0 = vide
        self.rows = rows
        self.cols = cols
        self.boxes = boxes

    @classmethod
    def from_grid(cls, grid: Grid) -> Optional["_State"]:
        """None si la grille de départ contient déjà un doublon."""
        state = cls([0] * 81, [0] * 9, [0] * 9, [0] * 9)
        for r in range(9):
            for c in range(9):
                digit = grid[r][c]
                if digit and not state.place(r * 9 + c, digit):
                    return None
        return state

    def copy(self) -> "_State":
        return _State(self.values[:], self.rows[:], self.cols[:], self.boxes[:])

    def candidates(self, index: int) -> int:
        r, c = divmod(index, 9)
        return ALL_DIGITS & ~(self.rows[r] | self.cols[c] | self.boxes[_box(r, c)])

    def place(self, index: int, digit: int) -> bool:
        """Pose un chiffre ; False s'il est déjà présent dans la ligne, la colonne ou le carré."""
        r, c = divmod(index, 9)
        b, bit = _box(r, c), _bit(digit)
        if (self.rows[r] | self.cols[c] | self.boxes[b]) & bit:
            return False
        self.values[index] = digit
        self.rows[r] |= bit
        self.cols[c] |= bit
        self.boxes[b] |= bit
        return True

    def to_grid(self) -> Grid:
        return [self.values[r * 9 : (r + 1) * 9] for r in range(9)]


@SOLVERS.register("constraint_prop")
class ConstraintPropagationSolver(SudokuSolver):
    """Paramètre optionnel : max_nodes (garde-fou, 200 000 par défaut)."""

    def solve(self, grid: Grid) -> SolveResult:
        self._nodes = 0
        self._max_nodes = int(self.params.get("max_nodes", 200_000))
        self._solutions: List[Grid] = []

        state = _State.from_grid(grid)
        if state is not None:
            self._search(state)

        stats = {"nodes": float(self._nodes), "solutions_found": float(len(self._solutions))}
        if not self._solutions:
            return SolveResult(SolveStatus.UNSOLVABLE, stats=stats)
        status = SolveStatus.SOLVED if len(self._solutions) == 1 else SolveStatus.MULTIPLE_SOLUTIONS
        return SolveResult(status, solution=self._solutions[0], stats=stats)

    def _search(self, state: _State) -> None:
        """Remplit self._solutions (s'arrête dès qu'il y en a 2)."""
        self._nodes += 1
        if self._nodes > self._max_nodes:
            raise RuntimeError(f"Solveur interrompu après {self._max_nodes} nœuds")
        if not self._propagate(state):
            return

        # Case vide avec le moins de candidats (MRV).
        best_index, best_mask, best_count = -1, 0, 10
        for index, value in enumerate(state.values):
            if value:
                continue
            mask = state.candidates(index)
            count = bin(mask).count("1")
            if count < best_count:
                best_index, best_mask, best_count = index, mask, count
                if count == 2:
                    break  # impossible de faire mieux après la propagation

        if best_index == -1:  # plus aucune case vide : solution trouvée
            self._solutions.append(state.to_grid())
            return

        for digit in _digits(best_mask):
            child = state.copy()
            child.place(best_index, digit)
            self._search(child)
            if len(self._solutions) >= 2:
                return

    @staticmethod
    def _propagate(state: _State) -> bool:
        """Remplit les cases à candidat unique tant que possible ; False si impasse."""
        changed = True
        while changed:
            changed = False
            for index, value in enumerate(state.values):
                if value:
                    continue
                mask = state.candidates(index)
                if mask == 0:
                    return False
                if mask & (mask - 1) == 0:  # un seul bit à 1 : un seul candidat
                    state.place(index, mask.bit_length() - 1)
                    changed = True
        return True
