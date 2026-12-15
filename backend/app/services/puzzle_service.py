"""Puzzle service — loads, validates, and exposes the puzzle dataset.

Module-level startup validation runs automatically on import:
  1. Schema check: exactly 30 entries, required fields, valid grid format.
  2. Unique-solution check: each puzzle must have exactly one solution.

Raises RuntimeError on any violation so the application refuses to start.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from app.config import DATASET_PATH
from app.models.puzzle import Difficulty, Puzzle

# ---------------------------------------------------------------------------
# Lightweight backtracking solver — used ONLY for unique-solution verification
# (not the production solvers)
# ---------------------------------------------------------------------------

def _is_valid_placement(board: list[list[int]], row: int, col: int, digit: int) -> bool:
    """Return True if placing *digit* at (row, col) violates no Sudoku constraint."""
    # Row check
    if digit in board[row]:
        return False
    # Column check
    if digit in (board[r][col] for r in range(9)):
        return False
    # 3×3 box check
    box_row, box_col = (row // 3) * 3, (col // 3) * 3
    for r in range(box_row, box_row + 3):
        for c in range(box_col, box_col + 3):
            if board[r][c] == digit:
                return False
    return True


def _count_solutions(board: list[list[int]], limit: int = 2) -> int:
    """Count solutions up to *limit*, stopping as soon as the limit is reached.

    Returns 0, 1, or *limit* (meaning "limit or more solutions found").
    """
    # Find the next empty cell
    empty: Optional[tuple[int, int]] = None
    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                empty = (r, c)
                break
        if empty is not None:
            break

    if empty is None:
        # Board is full — one solution found at this branch
        return 1

    row, col = empty
    count = 0
    for digit in range(1, 10):
        if _is_valid_placement(board, row, col, digit):
            board[row][col] = digit
            count += _count_solutions(board, limit)
            board[row][col] = 0
            if count >= limit:
                return count
    return count


def _verify_unique_solution(grid: str) -> None:
    """Raise RuntimeError if *grid* does not have exactly one solution."""
    board: list[list[int]] = [
        [int(grid[r * 9 + c]) for c in range(9)]
        for r in range(9)
    ]
    n = _count_solutions(board, limit=2)
    if n == 0:
        raise RuntimeError(f"Puzzle has no solution: {grid[:20]}...")
    if n >= 2:
        raise RuntimeError(f"Puzzle has multiple solutions: {grid[:20]}...")


# ---------------------------------------------------------------------------
# Schema validation helpers
# ---------------------------------------------------------------------------

_REQUIRED_FIELDS = {"id", "difficulty", "grid"}
_VALID_DIFFICULTIES = {"easy", "medium", "hard"}


def _validate_schema(raw: list[dict]) -> None:
    """Raise RuntimeError if the raw dataset does not meet the schema contract."""
    if len(raw) != 30:
        raise RuntimeError(
            f"Dataset must contain exactly 30 puzzles; found {len(raw)}."
        )

    seen_ids: set[int] = set()
    for i, entry in enumerate(raw):
        # Required fields present
        missing = _REQUIRED_FIELDS - entry.keys()
        if missing:
            raise RuntimeError(
                f"Puzzle at index {i} is missing fields: {missing}"
            )

        # id is a unique integer
        pid = entry["id"]
        if not isinstance(pid, int):
            raise RuntimeError(f"Puzzle at index {i} has non-integer id: {pid!r}")
        if pid in seen_ids:
            raise RuntimeError(f"Duplicate puzzle id: {pid}")
        seen_ids.add(pid)

        # difficulty is one of the allowed values
        diff = entry["difficulty"]
        if diff not in _VALID_DIFFICULTIES:
            raise RuntimeError(
                f"Puzzle {pid} has invalid difficulty {diff!r}; "
                f"expected one of {_VALID_DIFFICULTIES}."
            )

        # grid is exactly 81 characters of digits 0–9
        grid = entry["grid"]
        if not isinstance(grid, str):
            raise RuntimeError(f"Puzzle {pid} grid is not a string.")
        if len(grid) != 81:
            raise RuntimeError(
                f"Puzzle {pid} grid length is {len(grid)}; expected 81."
            )
        if not all(ch.isdigit() for ch in grid):
            raise RuntimeError(
                f"Puzzle {pid} grid contains non-digit characters."
            )


# ---------------------------------------------------------------------------
# Module-level startup — load, validate schema, verify unique solutions
# ---------------------------------------------------------------------------

def _load_and_validate(path: Path) -> list[Puzzle]:
    """Load puzzles from *path* and run all startup checks.

    Raises RuntimeError on any failure so the app refuses to start.
    """
    if not path.exists():
        raise RuntimeError(f"Puzzle dataset not found at {path}")

    with path.open("r", encoding="utf-8") as fh:
        raw: list[dict] = json.load(fh)

    _validate_schema(raw)

    puzzles: list[Puzzle] = []
    for entry in raw:
        _verify_unique_solution(entry["grid"])
        puzzles.append(
            Puzzle(
                id=entry["id"],
                difficulty=Difficulty(entry["difficulty"]),
                grid=entry["grid"],
            )
        )

    return puzzles


# Run on import — raises RuntimeError if anything is wrong.
_puzzles: list[Puzzle] = _load_and_validate(DATASET_PATH)

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_all() -> list[Puzzle]:
    """Return all 30 puzzles."""
    return list(_puzzles)


def get_by_id(puzzle_id: int) -> Optional[Puzzle]:
    """Return the puzzle with the given *puzzle_id*, or None if not found."""
    for puzzle in _puzzles:
        if puzzle.id == puzzle_id:
            return puzzle
    return None
