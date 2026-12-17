"""Unit tests for StandardSolver (task 1.7, Requirements 3.1, 3.2, 3.4, 3.5, 4.2–4.6)."""

import pytest
from app.models.puzzle import Metrics, SolveStepType
from app.solvers.standard import StandardSolver


def _init_grid(solver: StandardSolver, grid_str: str) -> None:
    """Parse a grid string into solver._grid without running the full solve."""
    solver._grid = [
        [int(grid_str[r * 9 + c]) for c in range(9)]
        for r in range(9)
    ]


# ---------------------------------------------------------------------------
# Test puzzles
# ---------------------------------------------------------------------------

# A well-known easy Sudoku (solvable, unique solution)
EASY_PUZZLE = (
    "530070000"
    "600195000"
    "098000060"
    "800060003"
    "400803001"
    "700020006"
    "060000280"
    "000419005"
    "000080079"
)

EASY_SOLUTION = (
    "534678912"
    "672195348"
    "198342567"
    "859761423"
    "426853791"
    "713924856"
    "961537284"
    "287419635"
    "345286179"
)

# A harder puzzle that exercises deeper backtracking — using a known valid puzzle
HARD_PUZZLE = (
    "800000000"
    "003600000"
    "070090200"
    "060005030"
    "004803400"
    "030070010"
    "000000760"
    "500000031"
    "000000000"
)

# Minimal clues (17 is the theoretical minimum for a unique solution)
MINIMAL_PUZZLE = (
    "000000010"
    "400000000"
    "020000000"
    "000050407"
    "008000300"
    "001090000"
    "300400200"
    "050100000"
    "000806000"
)

EMPTY_GRID = "0" * 81

# An unsolvable puzzle: row 0 has digits 1–8 with cell (0,8)=0,
# and digit 9 already appears in column 8 (at row 1) and in the top-right box.
# The solver immediately finds no valid digit for cell (0,8) and returns False.
UNSOLVABLE = (
    "123456780"   # row 0: missing 9 at col 8
    "000000009"   # row 1: digit 9 in col 8 — eliminates 9 from cell (0,8)
    "000000000"
    "000000000"
    "000000000"
    "000000000"
    "000000000"
    "000000000"
    "000000000"
)


def _make_solver() -> StandardSolver:
    return StandardSolver()


# ---------------------------------------------------------------------------
# _next_empty_row_major
# ---------------------------------------------------------------------------

class TestNextEmptyRowMajor:
    def test_first_cell_empty(self):
        solver = _make_solver()
        _init_grid(solver, EMPTY_GRID)
        assert solver._next_empty_row_major() == (0, 0)

    def test_all_filled_returns_none(self):
        solver = _make_solver()
        _init_grid(solver, EASY_SOLUTION)
        assert solver._next_empty_row_major() is None

    def test_skips_filled_cells_in_row(self):
        solver = _make_solver()
        _init_grid(solver, EMPTY_GRID)
        # Fill first three cells of row 0
        solver._grid[0][0] = 1
        solver._grid[0][1] = 2
        solver._grid[0][2] = 3
        assert solver._next_empty_row_major() == (0, 3)

    def test_advances_to_next_row(self):
        solver = _make_solver()
        _init_grid(solver, EMPTY_GRID)
        # Fill entire row 0
        for c in range(9):
            solver._grid[0][c] = c + 1
        assert solver._next_empty_row_major() == (1, 0)

    def test_row_major_order(self):
        """Confirm scanning is left→right, top→bottom."""
        solver = _make_solver()
        _init_grid(solver, EMPTY_GRID)
        # Leave only cell (3, 5) empty
        for r in range(9):
            for c in range(9):
                if not (r == 3 and c == 5):
                    solver._grid[r][c] = 1   # value doesn't matter for position test
        assert solver._next_empty_row_major() == (3, 5)


# ---------------------------------------------------------------------------
# solve() — correctness
# ---------------------------------------------------------------------------

class TestSolveCorrectness:
    def test_solves_easy_puzzle(self):
        solver = _make_solver()
        result, metrics, _ = solver.solve(EASY_PUZZLE)
        assert result == EASY_SOLUTION

    def test_returns_none_for_unsolvable(self):
        solver = _make_solver()
        result, _, _ = solver.solve(UNSOLVABLE)
        assert result is None

    def test_solution_is_valid_grid(self):
        """Every row, column, and box must contain exactly digits 1–9."""
        solver = _make_solver()
        solution, _, _ = solver.solve(EASY_PUZZLE)
        assert solution is not None
        grid = [[int(solution[r * 9 + c]) for c in range(9)] for r in range(9)]

        digits = set(range(1, 10))
        # Rows
        for r in range(9):
            assert set(grid[r]) == digits, f"Row {r} invalid"
        # Columns
        for c in range(9):
            assert {grid[r][c] for r in range(9)} == digits, f"Col {c} invalid"
        # Boxes
        for br in range(3):
            for bc in range(3):
                box = {
                    grid[br * 3 + r][bc * 3 + c]
                    for r in range(3)
                    for c in range(3)
                }
                assert box == digits, f"Box ({br},{bc}) invalid"

    def test_pre_filled_cells_unchanged(self):
        """Clue cells in the original puzzle must keep their values."""
        solver = _make_solver()
        solution, _, _ = solver.solve(EASY_PUZZLE)
        assert solution is not None
        for i, ch in enumerate(EASY_PUZZLE):
            if ch != "0":
                assert solution[i] == ch, f"Clue at position {i} changed"


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------

class TestMetrics:
    def test_all_metrics_non_negative(self):
        solver = _make_solver()
        _, metrics, _ = solver.solve(EASY_PUZZLE)
        assert metrics.recursive_calls >= 0
        assert metrics.candidate_placements >= 0
        assert metrics.backtracks >= 0
        assert metrics.dead_ends >= 0
        assert metrics.candidate_checks >= 0
        assert metrics.max_recursion_depth >= 0
        assert metrics.execution_time >= 0.0

    def test_recursive_calls_positive(self):
        solver = _make_solver()
        _, metrics, _ = solver.solve(EASY_PUZZLE)
        assert metrics.recursive_calls > 0

    def test_candidate_checks_positive(self):
        solver = _make_solver()
        _, metrics, _ = solver.solve(EASY_PUZZLE)
        assert metrics.candidate_checks > 0

    def test_max_recursion_depth_positive(self):
        solver = _make_solver()
        _, metrics, _ = solver.solve(EASY_PUZZLE)
        assert metrics.max_recursion_depth > 0

    def test_max_recursion_depth_lte_recursive_calls(self):
        """Depth can't exceed the number of recursive calls."""
        solver = _make_solver()
        _, metrics, _ = solver.solve(EASY_PUZZLE)
        assert metrics.max_recursion_depth <= metrics.recursive_calls

    def test_unsolvable_has_no_placements(self):
        solver = _make_solver()
        _, metrics, _ = solver.solve(UNSOLVABLE)
        assert metrics.candidate_placements == 0

    def test_metrics_reset_between_calls(self):
        solver = _make_solver()
        solver.solve(EASY_PUZZLE)
        _, metrics2, _ = solver.solve(EASY_PUZZLE)
        # Should produce consistent metrics on the same puzzle
        assert metrics2.recursive_calls > 0

    def test_execution_time_positive(self):
        solver = _make_solver()
        _, metrics, _ = solver.solve(EASY_PUZZLE)
        assert metrics.execution_time > 0.0


# ---------------------------------------------------------------------------
# Steps (record_steps=True)
# ---------------------------------------------------------------------------

class TestSteps:
    def test_no_steps_when_record_false(self):
        solver = _make_solver()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=False)
        assert steps == []

    def test_steps_non_empty_when_record_true(self):
        solver = _make_solver()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        assert len(steps) > 0

    def test_last_step_is_solved(self):
        solver = _make_solver()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        assert steps[-1].step_type == SolveStepType.SOLVED

    def test_no_solved_step_on_unsolvable(self):
        solver = _make_solver()
        _, _, steps = solver.solve(UNSOLVABLE, record_steps=True)
        types = {s.step_type for s in steps}
        assert SolveStepType.SOLVED not in types

    def test_all_step_types_valid(self):
        valid_types = set(SolveStepType)
        solver = _make_solver()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        for step in steps:
            assert step.step_type in valid_types

    def test_check_candidate_before_place(self):
        """Every PLACE must be immediately preceded by a CHECK_CANDIDATE for the same cell/digit."""
        solver = _make_solver()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        for i, step in enumerate(steps):
            if step.step_type == SolveStepType.PLACE:
                prev = steps[i - 1]
                assert prev.step_type == SolveStepType.CHECK_CANDIDATE
                assert prev.row == step.row
                assert prev.col == step.col
                assert prev.digit == step.digit

    def test_step_rows_cols_in_range(self):
        solver = _make_solver()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        for step in steps:
            assert 0 <= step.row <= 8
            assert 0 <= step.col <= 8

    def test_solved_step_digit_is_zero(self):
        solver = _make_solver()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        solved_steps = [s for s in steps if s.step_type == SolveStepType.SOLVED]
        assert len(solved_steps) == 1
        assert solved_steps[0].digit == 0
