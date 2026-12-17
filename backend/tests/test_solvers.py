"""Property tests for Solver Correctness — Properties 5, 6, 7, 8.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 10.3**
"""

import json
from pathlib import Path

import pytest

from app.models.puzzle import Metrics, SolveStepType
from app.solvers.mrv import MRVSolver
from app.solvers.standard import StandardSolver

# ---------------------------------------------------------------------------
# Load the 30-puzzle dataset
# ---------------------------------------------------------------------------

_PUZZLES_PATH = (
    Path(__file__).parent.parent / "app" / "data" / "puzzles.json"
)

with _PUZZLES_PATH.open() as _f:
    _PUZZLES: list[dict] = json.load(_f)

assert len(_PUZZLES) == 30, f"Expected 30 puzzles, got {len(_PUZZLES)}"

# ---------------------------------------------------------------------------
# Full 30-puzzle × 2-algorithm parametrization (60 cases) — Properties 5, 7, 8
# Build parametrize ids for readability: "id=1-easy-standard", etc.
# ---------------------------------------------------------------------------
_PUZZLE_ALGO_PARAMS = [
    pytest.param(puzzle, algo_name, id=f"id={puzzle['id']}-{puzzle['difficulty']}-{algo_name}")
    for puzzle in _PUZZLES
    for algo_name in ("standard", "mrv")
]

# 30-puzzle params for Property 6 (identity check: same puzzle, both algorithms)
_ALL_PUZZLE_PARAMS = [
    pytest.param(puzzle, id=f"id={puzzle['id']}-{puzzle['difficulty']}")
    for puzzle in _PUZZLES
]

_SOLVER_MAP = {
    "standard": StandardSolver,
    "mrv": MRVSolver,
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _digits_1_to_9_once(cells: list[int]) -> bool:
    """Return True when *cells* contains each of 1–9 exactly once."""
    return sorted(cells) == list(range(1, 10))


def _assert_valid_solution(original_grid: str, solution: str) -> None:
    """Assert *solution* is a valid complete Sudoku that respects *original_grid*."""
    assert len(solution) == 81, "Solution must be 81 characters"
    assert all(ch.isdigit() and ch != "0" for ch in solution), (
        "Solution must contain only digits 1–9 (no zeros)"
    )

    rows = [[int(solution[r * 9 + c]) for c in range(9)] for r in range(9)]

    # Each row contains 1–9 exactly once
    for r, row in enumerate(rows):
        assert _digits_1_to_9_once(row), f"Row {r} is not 1–9: {row}"

    # Each column contains 1–9 exactly once
    for c in range(9):
        col = [rows[r][c] for r in range(9)]
        assert _digits_1_to_9_once(col), f"Column {c} is not 1–9: {col}"

    # Each 3×3 box contains 1–9 exactly once
    for box_r in range(3):
        for box_c in range(3):
            box = [
                rows[box_r * 3 + dr][box_c * 3 + dc]
                for dr in range(3)
                for dc in range(3)
            ]
            assert _digits_1_to_9_once(box), (
                f"Box ({box_r},{box_c}) is not 1–9: {box}"
            )

    # Pre-filled cells must be unchanged
    for i, ch in enumerate(original_grid):
        if ch != "0":
            assert solution[i] == ch, (
                f"Pre-filled cell {i} changed from {ch!r} to {solution[i]!r}"
            )


def _assert_all_metrics_non_negative(metrics: Metrics) -> None:
    """Assert all 7 metric fields are present and ≥ 0."""
    assert metrics.recursive_calls >= 0,       "recursive_calls < 0"
    assert metrics.candidate_placements >= 0,  "candidate_placements < 0"
    assert metrics.backtracks >= 0,            "backtracks < 0"
    assert metrics.dead_ends >= 0,             "dead_ends < 0"
    assert metrics.candidate_checks >= 0,      "candidate_checks < 0"
    assert metrics.max_recursion_depth >= 0,   "max_recursion_depth < 0"
    assert metrics.execution_time >= 0.0,      "execution_time < 0"


# ---------------------------------------------------------------------------
# Property 5: Solver Correctness — Valid Solution for Any Dataset Puzzle
# ---------------------------------------------------------------------------

class TestProperty5SolverCorrectness:
    """
    Property 5: For any puzzle in the 30-puzzle dataset, solving with either
    "standard" or "mrv" returns a fully valid Sudoku grid with pre-filled
    cells unchanged.

    **Validates: Requirements 3.1, 3.2, 3.3**
    """

    @pytest.mark.parametrize("puzzle, algo_name", _PUZZLE_ALGO_PARAMS)
    def test_valid_solution_and_prefilled_cells_unchanged(
        self, puzzle: dict, algo_name: str
    ) -> None:
        solver = _SOLVER_MAP[algo_name]()
        solution, metrics, _steps = solver.solve(puzzle["grid"])

        assert solution is not None, (
            f"Solver '{algo_name}' returned None for puzzle id={puzzle['id']}"
        )
        _assert_valid_solution(puzzle["grid"], solution)


# ---------------------------------------------------------------------------
# Property 6: Both Algorithms Produce Identical Solutions
# ---------------------------------------------------------------------------

class TestProperty6IdenticalSolutions:
    """
    Property 6: For any puzzle in the dataset, StandardSolver and MRVSolver
    must return the same solved grid.

    **Validates: Requirements 3.1, 10.3**
    """

    @pytest.mark.parametrize(
        "puzzle",
        _PUZZLES,
        ids=[f"id={p['id']}-{p['difficulty']}" for p in _PUZZLES],
    )
    def test_both_algorithms_produce_identical_solutions(self, puzzle: dict) -> None:
        standard_solution, _, _ = StandardSolver().solve(puzzle["grid"])
        mrv_solution, _, _ = MRVSolver().solve(puzzle["grid"])

        assert standard_solution is not None, (
            f"StandardSolver returned None for puzzle id={puzzle['id']}"
        )
        assert mrv_solution is not None, (
            f"MRVSolver returned None for puzzle id={puzzle['id']}"
        )
        assert standard_solution == mrv_solution, (
            f"Solvers disagree on puzzle id={puzzle['id']}: "
            f"standard={standard_solution!r}, mrv={mrv_solution!r}"
        )


# ---------------------------------------------------------------------------
# Property 7: All Seven Metrics Present
# ---------------------------------------------------------------------------

class TestProperty7AllMetricsPresent:
    """
    Property 7: For any puzzle solved by either algorithm, the response
    includes all 7 metric fields, each with a non-negative numeric value.

    **Validates: Requirements 3.4, 3.5**
    """

    @pytest.mark.parametrize("puzzle, algo_name", _PUZZLE_ALGO_PARAMS)
    def test_all_seven_metrics_present_and_non_negative(
        self, puzzle: dict, algo_name: str
    ) -> None:
        solver = _SOLVER_MAP[algo_name]()
        _solution, metrics, _steps = solver.solve(puzzle["grid"])

        assert isinstance(metrics, Metrics), "metrics must be a Metrics instance"
        _assert_all_metrics_non_negative(metrics)


# ---------------------------------------------------------------------------
# Property 8: Solve Step Sequence Integrity
# ---------------------------------------------------------------------------

_VALID_STEP_TYPES = set(SolveStepType)


class TestProperty8StepSequenceIntegrity:
    """
    Property 8: For any solve with record_steps=True on a solvable puzzle,
    the steps list is non-empty, every step_type is a valid SolveStepType,
    and the final step is SOLVED.

    **Validates: Requirements 4.1, 4.2, 4.3, 4.4, 4.5, 4.6**
    """

    @pytest.mark.parametrize("puzzle, algo_name", _PUZZLE_ALGO_PARAMS)
    def test_steps_non_empty_all_valid_types_final_is_solved(
        self, puzzle: dict, algo_name: str
    ) -> None:
        solver = _SOLVER_MAP[algo_name]()
        solution, _metrics, steps = solver.solve(puzzle["grid"], record_steps=True)

        assert solution is not None, (
            f"Solver '{algo_name}' returned None for puzzle id={puzzle['id']}"
        )

        # Non-empty
        assert len(steps) > 0, (
            f"Steps list is empty for puzzle id={puzzle['id']}, algo={algo_name}"
        )

        # All step_type values are valid
        for i, step in enumerate(steps):
            assert step.step_type in _VALID_STEP_TYPES, (
                f"Step {i} has invalid step_type={step.step_type!r} "
                f"(puzzle id={puzzle['id']}, algo={algo_name})"
            )

        # Final step is SOLVED
        assert steps[-1].step_type == SolveStepType.SOLVED, (
            f"Final step is {steps[-1].step_type!r}, expected SOLVED "
            f"(puzzle id={puzzle['id']}, algo={algo_name})"
        )
