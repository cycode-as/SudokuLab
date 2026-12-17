"""Tests for the enriched visualization step schema.

Verifies that SELECT_CELL, CHECK_CANDIDATE, PLACE, BACKTRACK, DEAD_END, and
SOLVED steps are emitted correctly by both solvers, that explanations are
non-empty, and that previous_value is set correctly on BACKTRACK steps.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.puzzle import SolveStepType
from app.solvers.mrv import MRVSolver
from app.solvers.standard import StandardSolver

client = TestClient(app)

# A known easy puzzle with backtracking activity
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

ALGORITHMS = ["standard", "mrv"]
SOLVER_MAP = {"standard": StandardSolver, "mrv": MRVSolver}


# ---------------------------------------------------------------------------
# Step field completeness
# ---------------------------------------------------------------------------

class TestStepFieldCompleteness:
    """Every step must carry explanation, previous_value, row, col, digit."""

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_all_steps_have_explanation(self, algo: str):
        solver = SOLVER_MAP[algo]()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        for i, step in enumerate(steps):
            assert isinstance(step.explanation, str), f"Step {i}: explanation not a string"
            assert len(step.explanation) > 0, f"Step {i} ({step.step_type}): explanation is empty"

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_all_steps_have_previous_value(self, algo: str):
        solver = SOLVER_MAP[algo]()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        for i, step in enumerate(steps):
            assert isinstance(step.previous_value, int), (
                f"Step {i}: previous_value not an int"
            )

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_backtrack_steps_previous_value_nonzero(self, algo: str):
        """BACKTRACK steps must carry the digit that was removed (previous_value > 0)."""
        solver = SOLVER_MAP[algo]()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        backtrack_steps = [s for s in steps if s.step_type == SolveStepType.BACKTRACK]
        for step in backtrack_steps:
            assert step.previous_value > 0, (
                f"BACKTRACK step at ({step.row},{step.col}) has previous_value=0; "
                f"expected the removed digit"
            )

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_backtrack_previous_value_matches_digit(self, algo: str):
        """BACKTRACK.previous_value must equal BACKTRACK.digit."""
        solver = SOLVER_MAP[algo]()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        for step in steps:
            if step.step_type == SolveStepType.BACKTRACK:
                assert step.previous_value == step.digit, (
                    f"BACKTRACK at ({step.row},{step.col}): "
                    f"digit={step.digit} but previous_value={step.previous_value}"
                )

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_place_steps_previous_value_is_zero(self, algo: str):
        """PLACE steps always place into an empty cell; previous_value must be 0."""
        solver = SOLVER_MAP[algo]()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        for step in steps:
            if step.step_type == SolveStepType.PLACE:
                assert step.previous_value == 0, (
                    f"PLACE at ({step.row},{step.col}) has previous_value={step.previous_value}; "
                    f"expected 0"
                )


# ---------------------------------------------------------------------------
# SELECT_CELL presence and content
# ---------------------------------------------------------------------------

class TestSelectCellSteps:
    """SELECT_CELL must appear, digit must be 0, explanation must reference the cell."""

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_select_cell_steps_present(self, algo: str):
        solver = SOLVER_MAP[algo]()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        select_steps = [s for s in steps if s.step_type == SolveStepType.SELECT_CELL]
        assert len(select_steps) > 0, f"{algo}: no SELECT_CELL steps emitted"

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_select_cell_digit_is_zero(self, algo: str):
        solver = SOLVER_MAP[algo]()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        for step in steps:
            if step.step_type == SolveStepType.SELECT_CELL:
                assert step.digit == 0, (
                    f"{algo}: SELECT_CELL digit={step.digit}, expected 0"
                )

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_select_cell_explanation_mentions_row_col(self, algo: str):
        solver = SOLVER_MAP[algo]()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        for step in steps:
            if step.step_type == SolveStepType.SELECT_CELL:
                exp = step.explanation.lower()
                assert "row" in exp and "col" in exp, (
                    f"{algo}: SELECT_CELL explanation does not mention row/col: {step.explanation!r}"
                )

    def test_mrv_select_cell_has_candidate_count(self):
        """MRV SELECT_CELL steps must include candidate_count."""
        solver = MRVSolver()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        for step in steps:
            if step.step_type == SolveStepType.SELECT_CELL:
                assert step.candidate_count is not None, (
                    "MRV SELECT_CELL step missing candidate_count"
                )
                assert 0 <= step.candidate_count <= 9, (
                    f"MRV candidate_count={step.candidate_count} out of range"
                )

    def test_mrv_select_cell_explanation_mentions_candidates(self):
        solver = MRVSolver()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        for step in steps:
            if step.step_type == SolveStepType.SELECT_CELL:
                assert "candidate" in step.explanation.lower(), (
                    f"MRV SELECT_CELL explanation doesn't mention candidates: {step.explanation!r}"
                )

    def test_standard_select_cell_explanation_mentions_row_major(self):
        solver = StandardSolver()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        select_steps = [s for s in steps if s.step_type == SolveStepType.SELECT_CELL]
        assert len(select_steps) > 0
        # At least the first SELECT_CELL should mention row-major ordering
        first = select_steps[0]
        assert "row" in first.explanation.lower()


# ---------------------------------------------------------------------------
# CHECK_CANDIDATE presence and content
# ---------------------------------------------------------------------------

class TestCheckCandidateSteps:
    """CHECK_CANDIDATE steps must appear between SELECT_CELL and PLACE/DEAD_END."""

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_check_candidate_steps_present(self, algo: str):
        solver = SOLVER_MAP[algo]()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        check_steps = [s for s in steps if s.step_type == SolveStepType.CHECK_CANDIDATE]
        assert len(check_steps) > 0, f"{algo}: no CHECK_CANDIDATE steps emitted"

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_check_candidate_digit_in_range(self, algo: str):
        solver = SOLVER_MAP[algo]()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        for step in steps:
            if step.step_type == SolveStepType.CHECK_CANDIDATE:
                assert 1 <= step.digit <= 9, (
                    f"{algo}: CHECK_CANDIDATE digit={step.digit} not in 1–9"
                )

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_check_candidate_explanation_mentions_digit(self, algo: str):
        solver = SOLVER_MAP[algo]()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        for step in steps:
            if step.step_type == SolveStepType.CHECK_CANDIDATE:
                assert str(step.digit) in step.explanation, (
                    f"{algo}: CHECK_CANDIDATE explanation doesn't mention digit {step.digit}: "
                    f"{step.explanation!r}"
                )

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_place_preceded_by_check_for_same_digit(self, algo: str):
        """Every PLACE must be immediately preceded by a CHECK_CANDIDATE for the same cell/digit."""
        solver = SOLVER_MAP[algo]()
        _, _, steps = solver.solve(EASY_PUZZLE, record_steps=True)
        for i, step in enumerate(steps):
            if step.step_type == SolveStepType.PLACE and i > 0:
                prev = steps[i - 1]
                assert prev.step_type == SolveStepType.CHECK_CANDIDATE, (
                    f"{algo}: PLACE at step {i} not preceded by CHECK_CANDIDATE "
                    f"(got {prev.step_type})"
                )
                assert prev.row == step.row and prev.col == step.col, (
                    f"{algo}: PLACE and preceding CHECK_CANDIDATE are for different cells"
                )
                assert prev.digit == step.digit, (
                    f"{algo}: PLACE digit={step.digit} but CHECK_CANDIDATE digit={prev.digit}"
                )


# ---------------------------------------------------------------------------
# API endpoint: enriched fields present in HTTP response
# ---------------------------------------------------------------------------

class TestVisualizeApiEnrichedFields:
    """The /api/solver/visualize response must include explanation and previous_value."""

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_steps_have_explanation_field(self, algo: str):
        resp = client.post(
            "/api/solver/visualize",
            json={"grid": EASY_PUZZLE, "algorithm": algo},
        )
        assert resp.status_code == 200
        for step in resp.json()["steps"]:
            assert "explanation" in step, f"Step missing 'explanation': {step}"
            assert isinstance(step["explanation"], str)
            assert len(step["explanation"]) > 0, f"Step explanation is empty: {step}"

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_steps_have_previous_value_field(self, algo: str):
        resp = client.post(
            "/api/solver/visualize",
            json={"grid": EASY_PUZZLE, "algorithm": algo},
        )
        assert resp.status_code == 200
        for step in resp.json()["steps"]:
            assert "previous_value" in step, f"Step missing 'previous_value': {step}"

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_select_cell_steps_in_response(self, algo: str):
        resp = client.post(
            "/api/solver/visualize",
            json={"grid": EASY_PUZZLE, "algorithm": algo},
        )
        assert resp.status_code == 200
        types = {s["step_type"] for s in resp.json()["steps"]}
        assert "SELECT_CELL" in types, f"{algo}: SELECT_CELL missing from response steps"

    @pytest.mark.parametrize("algo", ALGORITHMS)
    def test_check_candidate_steps_in_response(self, algo: str):
        resp = client.post(
            "/api/solver/visualize",
            json={"grid": EASY_PUZZLE, "algorithm": algo},
        )
        assert resp.status_code == 200
        types = {s["step_type"] for s in resp.json()["steps"]}
        assert "CHECK_CANDIDATE" in types, f"{algo}: CHECK_CANDIDATE missing from response steps"

    def test_mrv_candidate_count_in_select_cell(self):
        resp = client.post(
            "/api/solver/visualize",
            json={"grid": EASY_PUZZLE, "algorithm": "mrv"},
        )
        assert resp.status_code == 200
        for step in resp.json()["steps"]:
            if step["step_type"] == "SELECT_CELL":
                assert step.get("candidate_count") is not None, (
                    "MRV SELECT_CELL missing candidate_count"
                )
