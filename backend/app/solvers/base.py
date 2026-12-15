"""SolverBase — abstract base class shared by both backtracking solvers."""

import time
from abc import ABC, abstractmethod

from app.models.puzzle import Metrics, SolveStep, SolveStepType


class SolverBase(ABC):
    """Provides shared state and helpers for concrete solver subclasses."""

    # ------------------------------------------------------------------
    # Internal state (initialised / reset in solve())
    # ------------------------------------------------------------------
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
        """Parse *grid*, run the solver, and return (solution | None, metrics, steps).

        Parameters
        ----------
        grid:
            81-character string of digits (0 = empty cell).
        record_steps:
            When True the solver appends a SolveStep for every significant
            event; when False self._steps remains empty.

        Returns
        -------
        A 3-tuple of:
        - The solved grid as an 81-char string, or None if unsolvable.
        - A Metrics snapshot with all counters and execution_time filled in.
        - A (possibly empty) list of SolveStep records.
        """
        # 1. Parse grid string → 9×9 list of ints
        self._grid = [
            [int(grid[r * 9 + c]) for c in range(9)]
            for r in range(9)
        ]

        # 2. Reset metrics and steps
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

        # 3. Record start time
        self._start = time.perf_counter()

        # 4. Delegate to subclass
        solved = self._solve_internal(record_steps)

        # 5. Record elapsed time
        self._metrics.execution_time = time.perf_counter() - self._start

        # 6. Return results
        result_grid = self._board_to_str() if solved else None
        return result_grid, self._metrics, self._steps

    # ------------------------------------------------------------------
    # Abstract method — subclasses must implement
    # ------------------------------------------------------------------

    @abstractmethod
    def _solve_internal(self, record_steps: bool) -> bool:
        """Run the concrete solving algorithm.

        Returns True when the puzzle has been solved (self._grid filled),
        False when no solution exists.
        """

    # ------------------------------------------------------------------
    # Shared helpers
    # ------------------------------------------------------------------

    def _get_candidates(self, row: int, col: int) -> set[int]:
        """Return the set of legal digits for the empty cell at (row, col).

        Each of the 9 digits is tested; self._metrics.candidate_checks is
        incremented once per digit tested (always 9 per call).
        """
        candidates: set[int] = set()
        for digit in range(1, 10):
            self._metrics.candidate_checks += 1
            if self._is_valid(row, col, digit):
                candidates.add(digit)
        return candidates

    def _is_valid(self, row: int, col: int, digit: int) -> bool:
        """Return True if placing *digit* at (row, col) violates no constraint.

        Checks the row, column, and the 3×3 box that contains (row, col).
        Does NOT touch any metric counters.
        """
        # Row check
        if digit in self._grid[row]:
            return False

        # Column check
        for r in range(9):
            if self._grid[r][col] == digit:
                return False

        # 3×3 box check
        box_row = (row // 3) * 3
        box_col = (col // 3) * 3
        for r in range(box_row, box_row + 3):
            for c in range(box_col, box_col + 3):
                if self._grid[r][c] == digit:
                    return False

        return True

    def _emit(self, step_type: SolveStepType, row: int, col: int, digit: int) -> None:
        """Append a SolveStep to self._steps."""
        self._steps.append(
            SolveStep(step_type=step_type, row=row, col=col, digit=digit)
        )

    def _board_to_str(self) -> str:
        """Flatten self._grid back to an 81-character string."""
        return "".join(str(self._grid[r][c]) for r in range(9) for c in range(9))
