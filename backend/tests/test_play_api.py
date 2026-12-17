"""Tests for POST /api/solver/check and POST /api/solver/hint endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

# Easy puzzle #1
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

# Known empty cell in EASY_GRID: row 0, col 2 — correct answer is 4
EMPTY_ROW = 0
EMPTY_COL = 2
CORRECT_DIGIT = 4
WRONG_DIGIT   = 9


class TestCheckCellEndpoint:
    """POST /api/solver/check"""

    def test_correct_digit_returns_correct_true(self):
        resp = client.post("/api/solver/check", json={
            "grid": EASY_GRID, "row": EMPTY_ROW, "col": EMPTY_COL, "digit": CORRECT_DIGIT,
        })
        assert resp.status_code == 200
        assert resp.json()["correct"] is True

    def test_wrong_digit_returns_correct_false(self):
        resp = client.post("/api/solver/check", json={
            "grid": EASY_GRID, "row": EMPTY_ROW, "col": EMPTY_COL, "digit": WRONG_DIGIT,
        })
        assert resp.status_code == 200
        assert resp.json()["correct"] is False

    def test_digit_valid_per_sudoku_rules_but_wrong_per_solution(self):
        """A digit can satisfy row/col/box rules but still be wrong per solution."""
        # In the easy puzzle row 0, col 2: placing 4 is correct.
        # Placing 1 would be wrong even if it doesn't violate row/col/box uniqueness.
        resp = client.post("/api/solver/check", json={
            "grid": EASY_GRID, "row": EMPTY_ROW, "col": EMPTY_COL, "digit": 1,
        })
        assert resp.status_code == 200
        # digit 1 may or may not violate uniqueness — but it's not the solution value
        assert resp.json()["correct"] is False

    def test_solution_never_exposed(self):
        """Response must not contain the full solution string."""
        resp = client.post("/api/solver/check", json={
            "grid": EASY_GRID, "row": EMPTY_ROW, "col": EMPTY_COL, "digit": CORRECT_DIGIT,
        })
        body = resp.text
        # The response should only have 'correct', not an 81-char solution
        assert "correct" in body
        assert len(body) < 50  # a 81-char solution would make the body much larger

    def test_invalid_row_returns_422(self):
        resp = client.post("/api/solver/check", json={
            "grid": EASY_GRID, "row": 9, "col": 0, "digit": 5,
        })
        assert resp.status_code == 422

    def test_invalid_col_returns_422(self):
        resp = client.post("/api/solver/check", json={
            "grid": EASY_GRID, "row": 0, "col": 9, "digit": 5,
        })
        assert resp.status_code == 422

    def test_invalid_digit_returns_422(self):
        resp = client.post("/api/solver/check", json={
            "grid": EASY_GRID, "row": 0, "col": 2, "digit": 0,
        })
        assert resp.status_code == 422

    def test_malformed_grid_returns_422(self):
        resp = client.post("/api/solver/check", json={
            "grid": "tooshort", "row": 0, "col": 0, "digit": 5,
        })
        assert resp.status_code == 422

    @pytest.mark.parametrize("digit", [1, 2, 3, 4, 5, 6, 7, 8, 9])
    def test_all_digits_1_to_9_accepted(self, digit: int):
        resp = client.post("/api/solver/check", json={
            "grid": EASY_GRID, "row": EMPTY_ROW, "col": EMPTY_COL, "digit": digit,
        })
        assert resp.status_code == 200
        assert "correct" in resp.json()


class TestHintEndpoint:
    """POST /api/solver/hint"""

    def test_returns_correct_digit_for_empty_cell(self):
        resp = client.post("/api/solver/hint", json={
            "grid": EASY_GRID, "row": EMPTY_ROW, "col": EMPTY_COL,
        })
        assert resp.status_code == 200
        assert resp.json()["digit"] == CORRECT_DIGIT

    def test_digit_in_range_1_to_9(self):
        resp = client.post("/api/solver/hint", json={
            "grid": EASY_GRID, "row": EMPTY_ROW, "col": EMPTY_COL,
        })
        assert resp.status_code == 200
        assert 1 <= resp.json()["digit"] <= 9

    def test_response_does_not_contain_full_solution(self):
        """Only the single digit is returned, not the full 81-char solution."""
        resp = client.post("/api/solver/hint", json={
            "grid": EASY_GRID, "row": EMPTY_ROW, "col": EMPTY_COL,
        })
        body = resp.text
        assert "digit" in body
        assert len(body) < 30  # 81-char solution would be much longer

    def test_invalid_row_returns_422(self):
        resp = client.post("/api/solver/hint", json={
            "grid": EASY_GRID, "row": -1, "col": 0,
        })
        assert resp.status_code == 422

    def test_invalid_col_returns_422(self):
        resp = client.post("/api/solver/hint", json={
            "grid": EASY_GRID, "row": 0, "col": 10,
        })
        assert resp.status_code == 422

    def test_malformed_grid_returns_422(self):
        resp = client.post("/api/solver/hint", json={
            "grid": "badgrid", "row": 0, "col": 0,
        })
        assert resp.status_code == 422

    def test_multiple_empty_cells_all_return_valid_hints(self):
        """Sample several empty cells and verify each hint digit is 1–9."""
        empty_cells = [(r, c) for r in range(9) for c in range(9)
                       if EASY_GRID[r * 9 + c] == '0']
        # Test first 5 empty cells
        for row, col in empty_cells[:5]:
            resp = client.post("/api/solver/hint", json={
                "grid": EASY_GRID, "row": row, "col": col,
            })
            assert resp.status_code == 200
            assert 1 <= resp.json()["digit"] <= 9

    def test_check_and_hint_agree(self):
        """The hint digit must pass the check endpoint as correct."""
        hint_resp = client.post("/api/solver/hint", json={
            "grid": EASY_GRID, "row": EMPTY_ROW, "col": EMPTY_COL,
        })
        hint_digit = hint_resp.json()["digit"]

        check_resp = client.post("/api/solver/check", json={
            "grid": EASY_GRID, "row": EMPTY_ROW, "col": EMPTY_COL, "digit": hint_digit,
        })
        assert check_resp.json()["correct"] is True
