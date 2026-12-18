"""Tests du validateur, du solveur et de la réparation des erreurs de lecture."""

from __future__ import annotations

import pytest

from sudoku_cv.core.registry import SOLVERS, load_all
from sudoku_cv.core.types import CellPrediction, SolveStatus
from sudoku_cv.solver.ocr_repair import repair
from sudoku_cv.solver.validator import validate

load_all()


def parse(text: str):
    """81 caractères (0 ou . = vide) -> grille 9x9."""
    digits = [0 if ch in "0." else int(ch) for ch in text]
    assert len(digits) == 81
    return [digits[r * 9 : (r + 1) * 9] for r in range(9)]


EASY = parse("530070000600195000098000060800060003400803001700020006060000280000419005000080079")
EASY_SOLUTION = parse("534678912672195348198342567859761423426853791713924856961537284287419635345286179")
# Grille d'Arto Inkala, réputée parmi les plus difficiles.
HARD = parse("800000000003600000070090200050007000000045700000100030001000068008500010090000400")
EMPTY = [[0] * 9 for _ in range(9)]


@pytest.fixture
def solver():
    return SOLVERS.create("constraint_prop").load()


def is_complete_solution(puzzle, solution) -> bool:
    """La solution est complète, sans doublon, et respecte les chiffres de départ."""
    complete = all(1 <= v <= 9 for row in solution for v in row)
    keeps_givens = all(puzzle[r][c] in (0, solution[r][c]) for r in range(9) for c in range(9))
    return complete and keeps_givens and validate(solution).is_valid


# --- validateur ---------------------------------------------------------------


def test_validate_ok():
    assert validate(EASY).is_valid
    assert validate(EMPTY).is_valid


@pytest.mark.parametrize(
    "cells, expected",
    [
        ({(0, 0): 5, (0, 8): 5}, [(0, 0), (0, 8)]),  # même ligne
        ({(0, 4): 7, (8, 4): 7}, [(0, 4), (8, 4)]),  # même colonne
        ({(3, 3): 2, (5, 5): 2}, [(3, 3), (5, 5)]),  # même carré
    ],
)
def test_validate_conflicts(cells, expected):
    grid = [row[:] for row in EMPTY]
    for (r, c), digit in cells.items():
        grid[r][c] = digit
    result = validate(grid)
    assert not result.is_valid
    assert result.conflicts == expected


@pytest.mark.parametrize("bad", [EASY[:8], [row[:8] for row in EASY], [[10] * 9] * 9])
def test_validate_bad_shape(bad):
    with pytest.raises(ValueError):
        validate(bad)


# --- solveur ------------------------------------------------------------------


def test_solve_easy(solver):
    result = solver.solve(EASY)
    assert result.status == SolveStatus.SOLVED
    assert result.solution == EASY_SOLUTION


def test_solve_hard(solver):
    result = solver.solve(HARD)
    assert result.status == SolveStatus.SOLVED
    assert is_complete_solution(HARD, result.solution)


def test_already_solved(solver):
    result = solver.solve(EASY_SOLUTION)
    assert result.status == SolveStatus.SOLVED
    assert result.solution == EASY_SOLUTION


def test_empty_grid_has_multiple_solutions(solver):
    result = solver.solve(EMPTY)
    assert result.status == SolveStatus.MULTIPLE_SOLUTIONS
    assert is_complete_solution(EMPTY, result.solution)


def test_valid_but_unsolvable(solver):
    # Ligne 0 : 1..8, il manque le 9 en (0, 8)… mais le carré a déjà un 9 en (1, 8).
    grid = [row[:] for row in EMPTY]
    grid[0][:8] = [1, 2, 3, 4, 5, 6, 7, 8]
    grid[1][8] = 9
    assert validate(grid).is_valid
    assert solver.solve(grid).status == SolveStatus.UNSOLVABLE


def test_solver_does_not_modify_input(solver):
    grid = [row[:] for row in EASY]
    solver.solve(grid)
    assert grid == EASY


# --- réparation des erreurs de lecture -------------------------------------


def predictions_for(grid, overrides=None):
    """Prédictions « sûres » pour chaque case, sauf celles données dans overrides."""
    overrides = overrides or {}
    predictions = []
    for r in range(9):
        for c in range(9):
            if (r, c) in overrides:
                predictions.append(overrides[(r, c)])
            else:
                digit = grid[r][c]
                predictions.append(CellPrediction(digit, 0.99, [(digit, 0.99), ((digit % 9) + 1, 0.01)]))
    return predictions


def test_repair_fixes_misread_digit(solver):
    # Le 5 en (0, 0) a été lu comme un 3 (doublon avec le 3 en (0, 1)) ; le 2e choix du CNN est 5.
    read = [row[:] for row in EASY]
    read[0][0] = 3
    predictions = predictions_for(read, {(0, 0): CellPrediction(3, 0.55, [(3, 0.55), (5, 0.40), (8, 0.05)])})
    assert not validate(read).is_valid

    fixed = repair(read, predictions, solver)
    assert fixed is not None
    _grid, result, changes = fixed
    assert changes == [(0, 0, 3, 5)]
    assert result.status == SolveStatus.SOLVED
    assert result.solution == EASY_SOLUTION


def test_repair_gives_up_without_good_alternative(solver):
    read = [row[:] for row in EASY]
    read[0][0] = 3
    # Le classifieur ne propose aucun autre choix plausible pour cette case.
    predictions = predictions_for(read, {(0, 0): CellPrediction(3, 0.99, [(3, 0.99)])})
    assert repair(read, predictions, solver, max_suspects=1) is None
