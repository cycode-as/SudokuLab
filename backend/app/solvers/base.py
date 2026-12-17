"""SolverBase — abstract base class shared by both backtracking solvers."""

import time
from abc import ABC, abstractmethod
from typing import Optional

from app.models.puzzle import Metrics, SolveStep, SolveStepType


class SolverBase(ABC):
    """Provides shared state and helpers for concrete solver subclasses."""

    _grid: list[list[int]]
    _metrics: Metrics
    _steps: list[SolveStep]
    _depth: int
    _start: float

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def solve(
        self, grid: str, record_steps: bool = False
    ) -> tuple[str | None, Metrics, list[SolveStep]]:
        """Parse *grid*, run the solver, return (solution|None, metrics, steps)."""
        self._grid = [
            [int(grid[r * 9 + c]) for c in range(9)]
            for r in range(9)
        ]
        self._metrics = Metrics(
            recursive_calls=0,
            candidate_placements=0,
            backtracks=0,
            dead_ends=0,
            candidate_checks=0,
            max_recursion_depth=0,
            execution_time=0.0,
        )
        self._steps = []
        self._depth = 0
        self._start = time.perf_counter()

        solved = self._solve_internal(record_steps)

        self._metrics.execution_time = time.perf_counter() - self._start
        result_grid = self._board_to_str() if solved else None
        return result_grid, self._metrics, self._steps

    # ------------------------------------------------------------------
    # Abstract method
    # ------------------------------------------------------------------

    @abstractmethod
    def _solve_internal(self, record_steps: bool) -> bool:
        """Run the concrete solving algorithm."""

    # ------------------------------------------------------------------
    # Shared helpers
    # ------------------------------------------------------------------

    def _get_candidates(self, row: int, col: int) -> set[int]:
        """Return legal digits for (row, col), incrementing candidate_checks."""
        candidates: set[int] = set()
        for digit in range(1, 10):
            self._metrics.candidate_checks += 1
            if self._is_valid(row, col, digit):
                candidates.add(digit)
        return candidates

    def _is_valid(self, row: int, col: int, digit: int) -> bool:
        """Return True if placing digit at (row, col) violates no constraint."""
        if digit in self._grid[row]:
            return False
        for r in range(9):
            if self._grid[r][col] == digit:
                return False
        box_row = (row // 3) * 3
        box_col = (col // 3) * 3
        for r in range(box_row, box_row + 3):
            for c in range(box_col, box_col + 3):
                if self._grid[r][c] == digit:
                    return False
        return True

    def _emit(
        self,
        step_type: SolveStepType,
        row: int,
        col: int,
        digit: int,
        previous_value: int = 0,
        explanation: str = "",
        candidate_count: Optional[int] = None,
    ) -> None:
        """Append a SolveStep to self._steps."""
        self._steps.append(
            SolveStep(
                step_type=step_type,
                row=row,
                col=col,
                digit=digit,
                previous_value=previous_value,
                explanation=explanation,
                candidate_count=candidate_count,
            )
        )

    def _board_to_str(self) -> str:
        return "".join(str(self._grid[r][c]) for r in range(9) for c in range(9))
