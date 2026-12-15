"""Unit tests for SolverBase shared helpers (task 1.6, Requirement 3.4)."""

import pytest
from app.models.puzzle import Metrics, SolveStep, SolveStepType
from app.solvers.base import SolverBase


# ---------------------------------------------------------------------------
# Minimal concrete subclass so we can instantiate SolverBase
# ---------------------------------------------------------------------------

class _DummySolver(SolverBase):
    """Concrete solver that immediately reports 'solved' without touching the grid."""

    def _solve_internal(self, record_steps: bool) -> bool:  # noqa: ARG002
        return True


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

EASY_GRID = (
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

EMPTY_GRID = "0" * 81


def _make_solver() -> _DummySolver:
    return _DummySolver()


# ---------------------------------------------------------------------------
# solve() — entry point
# ---------------------------------------------------------------------------

class TestSolveEntryPoint:
    def test_returns_three_tuple(self):
        solver = _make_solver()
        result = solver.solve(EMPTY_GRID)
        assert isinstance(result, tuple)
        assert len(result) == 3

    def test_returns_metrics_instance(self):
        solver = _make_solver()
        _, metrics, _ = solver.solve(EMPTY_GRID)
        assert isinstance(metrics, Metrics)

    def test_returns_steps_list(self):
        solver = _make_solver()
        _, _, steps = solver.solve(EMPTY_GRID)
        assert isinstance(steps, list)

    def test_execution_time_is_non_negative(self):
        solver = _make_solver()
        _, metrics, _ = solver.solve(EMPTY_GRID)
        assert metrics.execution_time >= 0.0

    def test_all_seven_metric_fields_present_and_non_negative(self):
        solver = _make_solver()
        _, metrics, _ = solver.solve(EMPTY_GRID)
        assert metrics.recursive_calls >= 0
        assert metrics.candidate_placements >= 0
        assert metrics.backtracks >= 0
        assert metrics.dead_ends >= 0
        assert metrics.candidate_checks >= 0
        assert metrics.max_recursion_depth >= 0
        assert metrics.execution_time >= 0.0

    def test_metrics_reset_between_calls(self):
        """Each solve() call must start with fresh zero counters."""
        solver = _make_solver()
        solver.solve(EMPTY_GRID)
        _, metrics2, _ = solver.solve(EMPTY_GRID)
        # DummySolver doesn't increment anything, so all counters stay 0
        assert metrics2.recursive_calls == 0
        assert metrics2.backtracks == 0

    def test_steps_empty_when_record_steps_false(self):
        solver = _make_solver()
        _, _, steps = solver.solve(EMPTY_GRID, record_steps=False)
        assert steps == []

    def test_grid_parsed_correctly(self):
        """solve() must parse the 81-char string into a 9×9 list of ints."""
        solver = _make_solver()
        solver.solve(EASY_GRID)
        # Spot-check: first cell is '5', second is '3', third is '0'
        assert solver._grid[0][0] == 5
        assert solver._grid[0][1] == 3
        assert solver._grid[0][2] == 0

    def test_unsolvable_returns_none_grid(self):
        """When _solve_internal returns False the solution grid must be None."""

        class _FailSolver(SolverBase):
            def _solve_internal(self, record_steps: bool) -> bool:
                return False

        solver = _FailSolver()
        grid_str, metrics, steps = solver.solve(EMPTY_GRID)
        assert grid_str is None
        assert isinstance(metrics, Metrics)
        assert isinstance(steps, list)


# ---------------------------------------------------------------------------
# _is_valid()
# ---------------------------------------------------------------------------

class TestIsValid:
    def setup_method(self):
        self.solver = _make_solver()
        self.solver.solve(EMPTY_GRID)   # initialises _grid to all zeros

    def test_valid_on_empty_grid(self):
        assert self.solver._is_valid(0, 0, 5) is True

    def test_row_conflict_detected(self):
        self.solver._grid[0][3] = 5
        assert self.solver._is_valid(0, 0, 5) is False

    def test_col_conflict_detected(self):
        self.solver._grid[4][0] = 7
        assert self.solver._is_valid(0, 0, 7) is False

    def test_box_conflict_detected(self):
        # Place 3 in the top-left 3×3 box at a different cell
        self.solver._grid[1][1] = 3
        assert self.solver._is_valid(0, 2, 3) is False

    def test_no_false_positive_different_row(self):
        self.solver._grid[1][0] = 5
        # 5 is in row 1 but not row 0, same column; still invalid due to col check
        # Use a cell in a different column to isolate the row check
        assert self.solver._is_valid(0, 5, 5) is True  # different col & box

    def test_all_digits_valid_on_empty_grid(self):
        for digit in range(1, 10):
            assert self.solver._is_valid(0, 0, digit) is True


# ---------------------------------------------------------------------------
# _get_candidates()
# ---------------------------------------------------------------------------

class TestGetCandidates:
    def setup_method(self):
        self.solver = _make_solver()
        self.solver.solve(EMPTY_GRID)

    def test_all_digits_on_empty_grid(self):
        candidates = self.solver._get_candidates(0, 0)
        assert candidates == set(range(1, 10))

    def test_candidate_checks_incremented_by_9(self):
        """candidate_checks must increase by exactly 9 (one per digit tested)."""
        before = self.solver._metrics.candidate_checks
        self.solver._get_candidates(0, 0)
        assert self.solver._metrics.candidate_checks == before + 9

    def test_excludes_digit_present_in_row(self):
        self.solver._grid[0][4] = 7
        candidates = self.solver._get_candidates(0, 0)
        assert 7 not in candidates

    def test_excludes_digit_present_in_col(self):
        self.solver._grid[5][0] = 2
        candidates = self.solver._get_candidates(0, 0)
        assert 2 not in candidates

    def test_excludes_digit_present_in_box(self):
        self.solver._grid[2][2] = 9
        candidates = self.solver._get_candidates(0, 0)
        assert 9 not in candidates

    def test_returns_set(self):
        assert isinstance(self.solver._get_candidates(4, 4), set)

    def test_candidate_checks_accumulates_across_calls(self):
        self.solver._get_candidates(0, 0)
        self.solver._get_candidates(0, 0)
        assert self.solver._metrics.candidate_checks == 18


# ---------------------------------------------------------------------------
# _emit()
# ---------------------------------------------------------------------------

class TestEmit:
    def setup_method(self):
        self.solver = _make_solver()
        self.solver.solve(EMPTY_GRID)

    def test_emit_appends_step(self):
        self.solver._emit(SolveStepType.TRY, 3, 4, 7)
        assert len(self.solver._steps) == 1

    def test_emit_step_fields(self):
        self.solver._emit(SolveStepType.PLACE, 1, 2, 5)
        step = self.solver._steps[0]
        assert step.step_type == SolveStepType.PLACE
        assert step.row == 1
        assert step.col == 2
        assert step.digit == 5

    def test_emit_multiple_steps_in_order(self):
        self.solver._emit(SolveStepType.TRY, 0, 0, 1)
        self.solver._emit(SolveStepType.BACKTRACK, 0, 0, 1)
        self.solver._emit(SolveStepType.DEAD_END, 0, 0, 0)
        types = [s.step_type for s in self.solver._steps]
        assert types == [SolveStepType.TRY, SolveStepType.BACKTRACK, SolveStepType.DEAD_END]

    def test_emit_all_step_types(self):
        for step_type in SolveStepType:
            self.solver._emit(step_type, 0, 0, 0)
        emitted_types = {s.step_type for s in self.solver._steps}
        assert emitted_types == set(SolveStepType)
