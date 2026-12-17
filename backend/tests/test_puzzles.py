"""API endpoint tests for the puzzles router.

Covers Requirements 10.1, 10.2 — specifically Requirement 1 acceptance criteria
(AC 1.1–1.6) which map to the GET /api/puzzles and GET /api/puzzles/{id} endpoints.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

VALID_DIFFICULTIES = {"easy", "medium", "hard"}


# ---------------------------------------------------------------------------
# GET /api/puzzles — full list
# ---------------------------------------------------------------------------


class TestGetAllPuzzles:
    def test_returns_200(self):
        """Endpoint must respond with HTTP 200."""
        response = client.get("/api/puzzles")
        assert response.status_code == 200

    def test_returns_exactly_30_puzzles(self):
        """Dataset contains exactly 30 puzzles (Requirement 1.1)."""
        response = client.get("/api/puzzles")
        puzzles = response.json()
        assert len(puzzles) == 30

    def test_each_puzzle_has_required_fields(self):
        """Every puzzle must expose id, difficulty, and grid (Requirement 1.2)."""
        response = client.get("/api/puzzles")
        for puzzle in response.json():
            assert "id" in puzzle, f"Missing 'id' in puzzle: {puzzle}"
            assert "difficulty" in puzzle, f"Missing 'difficulty' in puzzle: {puzzle}"
            assert "grid" in puzzle, f"Missing 'grid' in puzzle: {puzzle}"

    def test_difficulty_values_are_valid(self):
        """Difficulty must be one of 'easy', 'medium', 'hard' (Requirement 1.2)."""
        response = client.get("/api/puzzles")
        for puzzle in response.json():
            assert puzzle["difficulty"] in VALID_DIFFICULTIES, (
                f"Puzzle {puzzle['id']} has invalid difficulty: {puzzle['difficulty']!r}"
            )

    def test_grid_is_81_digit_string(self):
        """Grid must be an 81-character string of digits (Requirement 1.2)."""
        response = client.get("/api/puzzles")
        for puzzle in response.json():
            grid = puzzle["grid"]
            assert isinstance(grid, str), (
                f"Puzzle {puzzle['id']} grid is not a string: {type(grid)}"
            )
            assert len(grid) == 81, (
                f"Puzzle {puzzle['id']} grid length is {len(grid)}, expected 81"
            )
            assert all(ch.isdigit() for ch in grid), (
                f"Puzzle {puzzle['id']} grid contains non-digit characters"
            )

    def test_puzzle_ids_are_unique(self):
        """Each puzzle must have a unique integer id."""
        response = client.get("/api/puzzles")
        ids = [p["id"] for p in response.json()]
        assert len(ids) == len(set(ids)), "Duplicate puzzle IDs found"

    def test_difficulty_distribution(self):
        """Dataset must contain exactly 10 easy, 10 medium, and 10 hard puzzles."""
        response = client.get("/api/puzzles")
        puzzles = response.json()
        counts = {d: sum(1 for p in puzzles if p["difficulty"] == d) for d in VALID_DIFFICULTIES}
        assert counts["easy"] == 10, f"Expected 10 easy puzzles, got {counts['easy']}"
        assert counts["medium"] == 10, f"Expected 10 medium puzzles, got {counts['medium']}"
        assert counts["hard"] == 10, f"Expected 10 hard puzzles, got {counts['hard']}"

    def test_response_is_json_list(self):
        """Response body must be a JSON array."""
        response = client.get("/api/puzzles")
        assert isinstance(response.json(), list)


# ---------------------------------------------------------------------------
# GET /api/puzzles/{id} — single puzzle by id
# ---------------------------------------------------------------------------


class TestGetPuzzleById:
    def test_valid_id_returns_200(self):
        """A request with a valid id must return HTTP 200 (Requirement 1.5)."""
        response = client.get("/api/puzzles/1")
        assert response.status_code == 200

    def test_valid_id_returns_correct_puzzle(self):
        """Response must contain the puzzle whose id matches the requested id (Requirement 1.5)."""
        response = client.get("/api/puzzles/1")
        puzzle = response.json()
        assert puzzle["id"] == 1

    def test_returned_puzzle_has_required_fields(self):
        """Single-puzzle response must include id, difficulty, and grid."""
        response = client.get("/api/puzzles/1")
        puzzle = response.json()
        assert "id" in puzzle
        assert "difficulty" in puzzle
        assert "grid" in puzzle

    def test_returned_puzzle_grid_is_valid(self):
        """Grid in single-puzzle response must be 81 digit characters."""
        response = client.get("/api/puzzles/1")
        grid = response.json()["grid"]
        assert isinstance(grid, str)
        assert len(grid) == 81
        assert all(ch.isdigit() for ch in grid)

    def test_each_stored_puzzle_retrievable_by_id(self):
        """Every puzzle returned by GET /api/puzzles must be retrievable by its id."""
        all_puzzles = client.get("/api/puzzles").json()
        for puzzle in all_puzzles:
            resp = client.get(f"/api/puzzles/{puzzle['id']}")
            assert resp.status_code == 200
            assert resp.json()["id"] == puzzle["id"]

    def test_invalid_id_returns_404(self):
        """A request with an id that does not match any puzzle must return HTTP 404 (Requirement 1.6)."""
        response = client.get("/api/puzzles/9999")
        assert response.status_code == 404

    def test_404_response_contains_detail(self):
        """HTTP 404 response must include a JSON body with a 'detail' field (Requirement 1.6)."""
        response = client.get("/api/puzzles/9999")
        body = response.json()
        assert "detail" in body

    def test_id_zero_returns_404(self):
        """ID 0 is not a valid puzzle id and must return HTTP 404."""
        response = client.get("/api/puzzles/0")
        assert response.status_code == 404

    def test_negative_id_returns_404_or_422(self):
        """Negative ids do not match any puzzle; expect 404 or 422."""
        response = client.get("/api/puzzles/-1")
        assert response.status_code in (404, 422)


# ---------------------------------------------------------------------------
# Startup verification — unique-solution guarantee
# ---------------------------------------------------------------------------


class TestStartupVerification:
    def test_app_starts_successfully(self):
        """If startup validation fails, TestClient construction raises; reaching this
        test means all 30 puzzles passed the unique-solution check (Requirement 1.3)."""
        # The TestClient was already constructed at module level.  If puzzle_service
        # raised a RuntimeError during startup, the import would have failed before
        # any test ran.  We exercise the client once more to confirm the app is live.
        response = client.get("/api/puzzles")
        assert response.status_code == 200

    def test_all_puzzles_loaded_after_startup(self):
        """All 30 puzzles must be available after the startup unique-solution check."""
        response = client.get("/api/puzzles")
        assert len(response.json()) == 30

    def test_startup_validation_rejects_app_with_bad_data(self, tmp_path, monkeypatch):
        """If the dataset contains a puzzle with no solution, startup must raise RuntimeError."""
        import json
        from pathlib import Path

        # Write a dataset with a single puzzle that has an invalid/unsolvable grid
        # (all 1s — clearly invalid Sudoku)
        bad_dataset = [
            {
                "id": 1,
                "difficulty": "easy",
                "grid": "1" * 81,  # violates every row/col/box constraint
            }
        ]
        bad_path = tmp_path / "bad_puzzles.json"
        bad_path.write_text(json.dumps(bad_dataset), encoding="utf-8")

        import app.services.puzzle_service as svc

        with pytest.raises(RuntimeError):
            svc._load_and_validate(bad_path)
