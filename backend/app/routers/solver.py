"""Solver router — exposes validate, solve, and visualize endpoints."""

import re

from fastapi import APIRouter, HTTPException

from app.models.requests import (
    CheckCellRequest,
    CheckCellResponse,
    HintRequest,
    HintResponse,
    SolveRequest,
    SolveResponse,
    ValidateRequest,
    ValidateResponse,
    VisualizeRequest,
    VisualizeResponse,
)
from app.solvers.mrv import MRVSolver
from app.solvers.standard import StandardSolver

router = APIRouter(prefix="/solver", tags=["solver"])

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_GRID_RE = re.compile(r"^[0-9]{81}$")


def _parse_grid(grid: str) -> list[list[int]]:
    """Return a 9×9 board from an 81-char digit string.

    Raises HTTPException 422 if the string is malformed.
    """
    if not _GRID_RE.match(grid):
        raise HTTPException(
            status_code=422,
            detail=(
                "grid must be an 81-character string of digits 0–9 "
                f"(received length {len(grid)!r})."
            ),
        )
    return [[int(grid[r * 9 + c]) for c in range(9)] for r in range(9)]


def _is_valid_placement(board: list[list[int]], row: int, col: int, digit: int) -> bool:
    """Return True if placing digit at (row, col) violates no Sudoku constraint."""
    if digit in board[row]:
        return False
    if digit in (board[r][col] for r in range(9)):
        return False
    box_row, box_col = (row // 3) * 3, (col // 3) * 3
    for r in range(box_row, box_row + 3):
        for c in range(box_col, box_col + 3):
            if board[r][c] == digit:
                return False
    return True


def _check_uniqueness(board: list[list[int]]) -> bool:
    """Return True if the given (possibly partial) board has no immediate constraint violations.

    Checks that every placed digit (1-9) appears at most once in each row,
    column, and 3×3 box.
    """
    for row in range(9):
        seen: set[int] = set()
        for col in range(9):
            d = board[row][col]
            if d != 0:
                if d in seen:
                    return False
                seen.add(d)

    for col in range(9):
        seen = set()
        for row in range(9):
            d = board[row][col]
            if d != 0:
                if d in seen:
                    return False
                seen.add(d)

    for box_row in range(0, 9, 3):
        for box_col in range(0, 9, 3):
            seen = set()
            for r in range(box_row, box_row + 3):
                for c in range(box_col, box_col + 3):
                    d = board[r][c]
                    if d != 0:
                        if d in seen:
                            return False
                        seen.add(d)

    return True


def _count_solutions(board: list[list[int]], limit: int = 2) -> int:
    """Count solutions up to *limit*, stopping early once the limit is reached."""
    empty = None
    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                empty = (r, c)
                break
        if empty is not None:
            break

    if empty is None:
        return 1  # board is full — one solution at this branch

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


def _make_solver(algorithm: str):
    """Return a solver instance for the given algorithm name.

    Raises HTTPException 422 for unknown algorithm values.
    """
    if algorithm == "standard":
        return StandardSolver()
    if algorithm == "mrv":
        return MRVSolver()
    raise HTTPException(
        status_code=422,
        detail=f"Unknown algorithm {algorithm!r}; expected 'standard' or 'mrv'.",
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.post("/validate", response_model=ValidateResponse)
def validate(body: ValidateRequest) -> ValidateResponse:
    """Validate an 81-char grid string and count its solutions (0, 1, or 2+).

    Returns HTTP 422 if the grid string is malformed (not 81 digits).
    """
    board = _parse_grid(body.grid)

    if not _check_uniqueness(board):
        return ValidateResponse(
            valid=False,
            solution_count=0,
            detail="Grid contains duplicate digits in a row, column, or box.",
        )

    solution_count = _count_solutions(board, limit=2)
    valid = solution_count == 1

    detail = ""
    if solution_count == 0:
        detail = "No solution exists for this grid."
    elif solution_count >= 2:
        detail = "Grid has multiple solutions."

    return ValidateResponse(valid=valid, solution_count=solution_count, detail=detail)


@router.post("/solve", response_model=SolveResponse)
def solve(body: SolveRequest) -> SolveResponse:
    """Solve a Sudoku grid with the specified algorithm.

    Returns HTTP 422 if the grid string is malformed.
    """
    _parse_grid(body.grid)  # validate format; raises 422 on bad input
    solver = _make_solver(body.algorithm)
    result_grid, metrics, _ = solver.solve(body.grid, record_steps=False)

    return SolveResponse(
        solved=result_grid is not None,
        grid=result_grid,
        metrics=metrics,
    )


@router.post("/visualize", response_model=VisualizeResponse)
def visualize(body: VisualizeRequest) -> VisualizeResponse:
    """Solve a grid and return intermediate solve steps plus metrics.

    detail_level="key"  — only SELECT_CELL, PLACE, BACKTRACK, DEAD_END, SOLVED
    detail_level="full" — every CHECK_CANDIDATE step included as well
    """
    _parse_grid(body.grid)
    solver = _make_solver(body.algorithm)
    _, metrics, steps = solver.solve(body.grid, record_steps=True)

    if body.detail_level == "key":
        _KEY_TYPES = {"SELECT_CELL", "PLACE", "BACKTRACK", "DEAD_END", "SOLVED"}
        steps = [s for s in steps if s.step_type.value in _KEY_TYPES]

    return VisualizeResponse(steps=steps, metrics=metrics)


@router.post("/check", response_model=CheckCellResponse)
def check_cell(body: CheckCellRequest) -> CheckCellResponse:
    """Return whether a digit is the correct answer for a specific cell.

    Solves the original puzzle and compares the solution at (row, col).
    The full solution is never returned — only a boolean.
    """
    if not (0 <= body.row <= 8 and 0 <= body.col <= 8):
        raise HTTPException(status_code=422, detail="row and col must be 0–8.")
    if not (1 <= body.digit <= 9):
        raise HTTPException(status_code=422, detail="digit must be 1–9.")

    _parse_grid(body.grid)
    solver = StandardSolver()
    solution, _, _ = solver.solve(body.grid)
    if solution is None:
        raise HTTPException(status_code=422, detail="Puzzle has no solution.")

    correct_digit = int(solution[body.row * 9 + body.col])
    return CheckCellResponse(correct=body.digit == correct_digit)


@router.post("/hint", response_model=HintResponse)
def hint(body: HintRequest) -> HintResponse:
    """Return the correct digit for a single empty cell.

    Only the digit for the requested cell is returned.
    The full solution string is never exposed.
    """
    if not (0 <= body.row <= 8 and 0 <= body.col <= 8):
        raise HTTPException(status_code=422, detail="row and col must be 0–8.")

    _parse_grid(body.grid)
    solver = StandardSolver()
    solution, _, _ = solver.solve(body.grid)
    if solution is None:
        raise HTTPException(status_code=422, detail="Puzzle has no solution.")

    digit = int(solution[body.row * 9 + body.col])
    if digit == 0:
        raise HTTPException(status_code=422, detail="Cell is already filled in the puzzle.")

    return HintResponse(digit=digit)
