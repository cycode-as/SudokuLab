"""Property-based and unit tests for the Solver API endpoints.

Properties covered:
  Property 2 — Grid Format Validation: Reject Invalid Inputs (Validates: Requirements 2.1)
  Property 3 — Conflict Detection                              (Validates: Requirements 2.2)
  Property 4 — Solution Count Range                            (Validates: Requirements 2.3)

Additional tests:
  POST /api/solver/solve   — success, unsolvable, bad algorithm → 422
  POST /api/solver/visualize — step ordering, SOLVED is last step
"""

import random
import string

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

# A known solvable puzzle (easy #1 from the dataset, single solution)
SOLVABLE_GRID = (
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

# A fully-solved valid grid (no zeros — unique solution by construction)
SOLVED_GRID = (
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

# A grid with no solution (too many constraints)
UNSOLVABLE_GRID = (
    "516849732"
    "973261854"
    "284375196"
    "135984270"
    "792136485"
    "468520000"
    "000000000"
    "000000000"
    "000000001"  # last row conflicts with the first row's 1 in col 8
)

# A grid with duplicate 5 in row 0 → conflict
CONFLICT_ROW = (
    "550070000"  # two 5s in row 0
    "600195000"
    "098000060"
    "800060003"
    "400803001"
    "700020006"
    "060000280"
    "000419005"
    "000080079"
)

# A grid with duplicate 5 in col 0 → conflict
CONFLICT_COL = (
    "530070000"
    "500195000"  # col 0 now has 5 twice (rows 0 and 1)
    "098000060"
    "800060003"
    "400803001"
    "700020006"
    "060000280"
    "000419005"
    "000080079"
)

# A grid with duplicate 5 in top-left box → conflict
CONFLICT_BOX = (
    "530070000"
    "650195000"  # 5 in row 1 col 0, plus 5 in row 0 col 0 → same box
    "098000060"
    "800060003"
    "400803001"
    "700020006"
    "060000280"
    "000419005"
    "000080079"
)

VALID_ALGORITHMS = ["standard", "mrv"]


def _random_digit_string(length: int) -> str:
    """Generate a random string of ASCII digits with the given length."""
    return "".join(random.choice(string.digits) for _ in range(length))


def _make_conflict_grid() -> str:
    """Return an 81-char grid that has a duplicate digit in row 0."""
    # Place digit 1 in both col 0 and col 1 of row 0; rest zeros
    return "11" + "0" * 79


# ---------------------------------------------------------------------------
# Property 2: Grid Format Validation — Reject Invalid Inputs
# Validates: Requirements 2.1
# ---------------------------------------------------------------------------

class TestProperty2GridFormatValidation:
    """**Validates: Requirements 2.1**

    For any string with length ≠ 81, or containing non-digit characters,
    POST /api/solver/validate must return HTTP 422.
    """

    # --- Length violations ---

    @pytest.mark.parametrize("length", [0, 1, 80, 82, 100, 162])
    def test_wrong_length_returns_422(self, length: int):
        grid = _random_digit_string(length)
        resp = client.post("/api/solver/validate", json={"grid": grid})
        assert resp.status_code == 422, (
            f"Expected 422 for grid of length {length}, got {resp.status_code}"
        )

    def test_empty_string_returns_422(self):
        resp = client.post("/api/solver/validate", json={"grid": ""})
        assert resp.status_code == 422

    def test_too_short_by_one_returns_422(self):
        resp = client.post("/api/solver/validate", json={"grid": "0" * 80})
        assert resp.status_code == 422

    def test_too_long_by_one_returns_422(self):
        resp = client.post("/api/solver/validate", json={"grid": "0" * 82})
        assert resp.status_code == 422

    # --- Non-digit character violations ---

    @pytest.mark.parametrize("bad_char", ["a", "Z", " ", ".", "-", "\n", "\t"])
    def test_non_digit_char_returns_422(self, bad_char: str):
        # Replace position 40 (middle of grid) with a non-digit
        grid = "0" * 40 + bad_char + "0" * 40
        resp = client.post("/api/solver/validate", json={"grid": grid})
        assert resp.status_code == 422, (
            f"Expected 422 for grid containing {bad_char!r}, got {resp.status_code}"
        )

    def test_grid_with_letter_at_start_returns_422(self):
        grid = "a" + "0" * 80
        resp = client.post("/api/solver/validate", json={"grid": grid})
        assert resp.status_code == 422

    def test_grid_with_space_at_end_returns_422(self):
        grid = "0" * 80 + " "
        resp = client.post("/api/solver/validate", json={"grid": grid})
        assert resp.status_code == 422

    def test_grid_all_letters_returns_422(self):
        grid = "a" * 81
        resp = client.post("/api/solver/validate", json={"grid": grid})
        assert resp.status_code == 422

    # --- Property sweep: 20 random wrong-length grids ---

    def test_property_random_wrong_lengths_all_return_422(self):
        random.seed(42)
        lengths = [random.randint(0, 200) for _ in range(20)]
        lengths = [l for l in lengths if l != 81]
        for length in lengths:
            grid = _random_digit_string(length)
            resp = client.post("/api/solver/validate", json={"grid": grid})
            assert resp.status_code == 422, (
                f"Expected 422 for length {length}, got {resp.status_code}"
            )

    # --- Boundary: exactly 81 all-zeros should be accepted (not 422) ---

    def test_all_zeros_81_accepted(self):
        resp = client.post("/api/solver/validate", json={"grid": "0" * 81})
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Property 3: Conflict Detection
# Validates: Requirements 2.2
# ---------------------------------------------------------------------------

class TestProperty3ConflictDetection:
    """**Validates: Requirements 2.2**

    For grids with any duplicate digit in a row, column, or 3×3 box,
    the endpoint must return HTTP 200 with valid=false.
    (NOT 422 — conflict grids are well-formed 81-digit strings.)
    """

    def test_duplicate_in_row_returns_valid_false(self):
        resp = client.post("/api/solver/validate", json={"grid": CONFLICT_ROW})
        assert resp.status_code == 200
        assert resp.json()["valid"] is False

    def test_duplicate_in_col_returns_valid_false(self):
        resp = client.post("/api/solver/validate", json={"grid": CONFLICT_COL})
        assert resp.status_code == 200
        assert resp.json()["valid"] is False

    def test_duplicate_in_box_returns_valid_false(self):
        resp = client.post("/api/solver/validate", json={"grid": CONFLICT_BOX})
        assert resp.status_code == 200
        assert resp.json()["valid"] is False

    def test_conflict_has_solution_count_zero(self):
        resp = client.post("/api/solver/validate", json={"grid": CONFLICT_ROW})
        assert resp.status_code == 200
        assert resp.json()["solution_count"] == 0

    def test_all_same_digit_conflict(self):
        # 81 ones — every row, column and box has conflicts
        resp = client.post("/api/solver/validate", json={"grid": "1" * 81})
        assert resp.status_code == 200
        assert resp.json()["valid"] is False

    def test_property_conflict_grids_never_return_422(self):
        """Conflict grids are syntactically valid — must return 200, not 422."""
        conflict_grids = [CONFLICT_ROW, CONFLICT_COL, CONFLICT_BOX, _make_conflict_grid()]
        for grid in conflict_grids:
            resp = client.post("/api/solver/validate", json={"grid": grid})
            assert resp.status_code == 200, (
                f"Conflict grid returned {resp.status_code}, expected 200"
            )

    def test_property_duplicate_in_last_row(self):
        # Duplicate 3 in row 8
        grid = "0" * 72 + "300000030"  # row 8 has two 3s
        resp = client.post("/api/solver/validate", json={"grid": grid})
        assert resp.status_code == 200
        assert resp.json()["valid"] is False

    def test_property_duplicate_in_last_col(self):
        # Digit 7 appears in col 8 at rows 0 and 8
        base = list("0" * 81)
        base[8] = "7"   # row 0, col 8
        base[80] = "7"  # row 8, col 8
        grid = "".join(base)
        resp = client.post("/api/solver/validate", json={"grid": grid})
        assert resp.status_code == 200
        assert resp.json()["valid"] is False

    def test_property_duplicate_in_bottom_right_box(self):
        # Two 9s in the bottom-right 3×3 box (rows 6-8, cols 6-8)
        base = list("0" * 81)
        base[6 * 9 + 6] = "9"
        base[8 * 9 + 8] = "9"
        grid = "".join(base)
        resp = client.post("/api/solver/validate", json={"grid": grid})
        assert resp.status_code == 200
        assert resp.json()["valid"] is False


# ---------------------------------------------------------------------------
# Property 4: Solution Count Range
# Validates: Requirements 2.3
# ---------------------------------------------------------------------------

class TestProperty4SolutionCountRange:
    """**Validates: Requirements 2.3**

    For any valid, conflict-free 81-char digit grid, solution_count ∈ {0, 1, 2}.
    """

    def test_solvable_grid_solution_count_in_range(self):
        resp = client.post("/api/solver/validate", json={"grid": SOLVABLE_GRID})
        assert resp.status_code == 200
        data = resp.json()
        assert data["solution_count"] in (0, 1, 2)

    def test_solvable_grid_solution_count_is_one(self):
        resp = client.post("/api/solver/validate", json={"grid": SOLVABLE_GRID})
        assert resp.status_code == 200
        assert resp.json()["solution_count"] == 1

    def test_solvable_grid_valid_true(self):
        resp = client.post("/api/solver/validate", json={"grid": SOLVABLE_GRID})
        assert resp.status_code == 200
        assert resp.json()["valid"] is True

    def test_solved_grid_valid_true_solution_count_one(self):
        resp = client.post("/api/solver/validate", json={"grid": SOLVED_GRID})
        assert resp.status_code == 200
        data = resp.json()
        assert data["valid"] is True
        assert data["solution_count"] == 1

    def test_all_zeros_solution_count_in_range(self):
        # All-empty grid has many solutions but endpoint caps count at 2
        resp = client.post("/api/solver/validate", json={"grid": "0" * 81})
        assert resp.status_code == 200
        data = resp.json()
        assert data["solution_count"] in (0, 1, 2)

    def test_all_zeros_solution_count_is_two(self):
        # All-empty grid has 2+ solutions, endpoint returns 2 (capped at limit=2)
        resp = client.post("/api/solver/validate", json={"grid": "0" * 81})
        assert resp.status_code == 200
        assert resp.json()["solution_count"] == 2

    def test_property_conflict_free_grids_solution_count_in_range(self):
        """Sweep multiple conflict-free grids; solution_count must be in {0,1,2}."""
        grids = [
            SOLVABLE_GRID,
            SOLVED_GRID,
            "0" * 81,
        ]
        for grid in grids:
            resp = client.post("/api/solver/validate", json={"grid": grid})
            assert resp.status_code == 200
            sc = resp.json()["solution_count"]
            assert sc in (0, 1, 2), (
                f"solution_count={sc} is not in {{0,1,2}} for grid starting {grid[:9]!r}"
            )

    def test_response_includes_solution_count_field(self):
        resp = client.post("/api/solver/validate", json={"grid": SOLVABLE_GRID})
        assert "solution_count" in resp.json()

    def test_response_includes_valid_field(self):
        resp = client.post("/api/solver/validate", json={"grid": SOLVABLE_GRID})
        assert "valid" in resp.json()


# ---------------------------------------------------------------------------
# POST /api/solver/solve — additional unit tests
# ---------------------------------------------------------------------------

class TestSolveEndpoint:
    """Unit tests for POST /api/solver/solve."""

    @pytest.mark.parametrize("algorithm", VALID_ALGORITHMS)
    def test_solvable_puzzle_returns_solved_true(self, algorithm: str):
        resp = client.post(
            "/api/solver/solve",
            json={"grid": SOLVABLE_GRID, "algorithm": algorithm},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["solved"] is True
        assert data["grid"] is not None
        assert len(data["grid"]) == 81

    @pytest.mark.parametrize("algorithm", VALID_ALGORITHMS)
    def test_solvable_puzzle_solution_has_no_zeros(self, algorithm: str):
        resp = client.post(
            "/api/solver/solve",
            json={"grid": SOLVABLE_GRID, "algorithm": algorithm},
        )
        assert resp.status_code == 200
        grid = resp.json()["grid"]
        assert "0" not in grid

    @pytest.mark.parametrize("algorithm", VALID_ALGORITHMS)
    def test_solvable_puzzle_metrics_present(self, algorithm: str):
        resp = client.post(
            "/api/solver/solve",
            json={"grid": SOLVABLE_GRID, "algorithm": algorithm},
        )
        assert resp.status_code == 200
        metrics = resp.json()["metrics"]
        for field in (
            "recursive_calls", "candidate_placements", "backtracks",
            "dead_ends", "candidate_checks", "max_recursion_depth", "execution_time",
        ):
            assert field in metrics
            assert metrics[field] >= 0

    @pytest.mark.parametrize("algorithm", VALID_ALGORITHMS)
    def test_unsolvable_grid_returns_solved_false(self, algorithm: str):
        resp = client.post(
            "/api/solver/solve",
            json={"grid": UNSOLVABLE_GRID, "algorithm": algorithm},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["solved"] is False
        assert data["grid"] is None

    def test_bad_algorithm_returns_422(self):
        resp = client.post(
            "/api/solver/solve",
            json={"grid": SOLVABLE_GRID, "algorithm": "unknown_algo"},
        )
        assert resp.status_code == 422

    def test_bad_algorithm_names_return_422(self):
        for algo in ["STANDARD", "MRV", "backtrack", "bfs", "", " "]:
            resp = client.post(
                "/api/solver/solve",
                json={"grid": SOLVABLE_GRID, "algorithm": algo},
            )
            assert resp.status_code == 422, (
                f"Expected 422 for algorithm={algo!r}, got {resp.status_code}"
            )

    def test_malformed_grid_returns_422(self):
        resp = client.post(
            "/api/solver/solve",
            json={"grid": "not81chars", "algorithm": "standard"},
        )
        assert resp.status_code == 422


# ---------------------------------------------------------------------------
# POST /api/solver/visualize — additional unit tests
# ---------------------------------------------------------------------------

class TestVisualizeEndpoint:
    """Unit tests for POST /api/solver/visualize."""

    VALID_STEP_TYPES = {"SELECT_CELL", "CHECK_CANDIDATE", "TRY", "PLACE", "BACKTRACK", "DEAD_END", "SOLVED"}

    @pytest.mark.parametrize("algorithm", VALID_ALGORITHMS)
    def test_steps_list_is_non_empty(self, algorithm: str):
        resp = client.post(
            "/api/solver/visualize",
            json={"grid": SOLVABLE_GRID, "algorithm": algorithm},
        )
        assert resp.status_code == 200
        assert len(resp.json()["steps"]) > 0

    @pytest.mark.parametrize("algorithm", VALID_ALGORITHMS)
    def test_last_step_is_solved(self, algorithm: str):
        resp = client.post(
            "/api/solver/visualize",
            json={"grid": SOLVABLE_GRID, "algorithm": algorithm},
        )
        assert resp.status_code == 200
        steps = resp.json()["steps"]
        assert steps[-1]["step_type"] == "SOLVED"

    @pytest.mark.parametrize("algorithm", VALID_ALGORITHMS)
    def test_all_step_types_are_valid(self, algorithm: str):
        resp = client.post(
            "/api/solver/visualize",
            json={"grid": SOLVABLE_GRID, "algorithm": algorithm},
        )
        assert resp.status_code == 200
        steps = resp.json()["steps"]
        for step in steps:
            assert step["step_type"] in self.VALID_STEP_TYPES

    @pytest.mark.parametrize("algorithm", VALID_ALGORITHMS)
    def test_steps_have_required_fields(self, algorithm: str):
        resp = client.post(
            "/api/solver/visualize",
            json={"grid": SOLVABLE_GRID, "algorithm": algorithm},
        )
        assert resp.status_code == 200
        for step in resp.json()["steps"]:
            assert "step_type" in step
            assert "row" in step
            assert "col" in step
            assert "digit" in step

    @pytest.mark.parametrize("algorithm", VALID_ALGORITHMS)
    def test_step_row_col_in_valid_range(self, algorithm: str):
        resp = client.post(
            "/api/solver/visualize",
            json={"grid": SOLVABLE_GRID, "algorithm": algorithm},
        )
        assert resp.status_code == 200
        for step in resp.json()["steps"]:
            assert 0 <= step["row"] <= 8
            assert 0 <= step["col"] <= 8

    @pytest.mark.parametrize("algorithm", VALID_ALGORITHMS)
    def test_metrics_present_in_visualize_response(self, algorithm: str):
        resp = client.post(
            "/api/solver/visualize",
            json={"grid": SOLVABLE_GRID, "algorithm": algorithm},
        )
        assert resp.status_code == 200
        metrics = resp.json()["metrics"]
        for field in (
            "recursive_calls", "candidate_placements", "backtracks",
            "dead_ends", "candidate_checks", "max_recursion_depth", "execution_time",
        ):
            assert field in metrics

    def test_malformed_grid_returns_422(self):
        resp = client.post(
            "/api/solver/visualize",
            json={"grid": "tooshort", "algorithm": "standard"},
        )
        assert resp.status_code == 422

    def test_bad_algorithm_returns_422(self):
        resp = client.post(
            "/api/solver/visualize",
            json={"grid": SOLVABLE_GRID, "algorithm": "badalgo"},
        )
        assert resp.status_code == 422

    @pytest.mark.parametrize("algorithm", VALID_ALGORITHMS)
    def test_solved_step_appears_only_once(self, algorithm: str):
        resp = client.post(
            "/api/solver/visualize",
            json={"grid": SOLVABLE_GRID, "algorithm": algorithm},
        )
        assert resp.status_code == 200
        solved_steps = [
            s for s in resp.json()["steps"] if s["step_type"] == "SOLVED"
        ]
        assert len(solved_steps) == 1
