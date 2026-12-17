"""StandardSolver — plain row-major backtracking solver."""

from app.models.puzzle import SolveStepType
from app.solvers.base import SolverBase


class StandardSolver(SolverBase):
    """Solves a Sudoku puzzle using plain backtracking.

    Cells are selected in row-major order (left → right, top → bottom).
    """

    def _next_empty_row_major(self) -> tuple[int, int] | None:
        for row in range(9):
            for col in range(9):
                if self._grid[row][col] == 0:
                    return row, col
        return None

    def _backtrack(self, record_steps: bool) -> bool:
        cell = self._next_empty_row_major()
        if cell is None:
            if record_steps:
                self._emit(
                    SolveStepType.SOLVED, 0, 0, 0,
                    explanation="All cells are filled. The puzzle is solved!",
                )
            return True

        row, col = cell
        self._metrics.recursive_calls += 1
        self._depth += 1
        self._metrics.max_recursion_depth = max(
            self._metrics.max_recursion_depth, self._depth
        )

        if record_steps:
            self._emit(
                SolveStepType.SELECT_CELL, row, col, 0,
                explanation=(
                    f"Standard Backtracking selects Row {row + 1}, Col {col + 1} — "
                    f"the next empty cell in row-major order (left to right, top to bottom)."
                ),
            )

        for digit in range(1, 10):
            self._metrics.candidate_checks += 1
            valid = self._is_valid(row, col, digit)

            if record_steps:
                if valid:
                    explanation = (
                        f"Checking {digit} in Row {row + 1}, Col {col + 1}: valid — "
                        f"no conflicts in the row, column, or 3×3 box."
                    )
                else:
                    explanation = (
                        f"Checking {digit} in Row {row + 1}, Col {col + 1}: invalid — "
                        f"{digit} already appears in the same row, column, or 3×3 box."
                    )
                self._emit(
                    SolveStepType.CHECK_CANDIDATE, row, col, digit,
                    explanation=explanation,
                )

            if valid:
                self._grid[row][col] = digit
                self._metrics.candidate_placements += 1

                if record_steps:
                    self._emit(
                        SolveStepType.PLACE, row, col, digit,
                        previous_value=0,
                        explanation=(
                            f"Placing {digit} in Row {row + 1}, Col {col + 1}. "
                            f"It satisfies all constraints. Proceeding to the next empty cell."
                        ),
                    )

                if self._backtrack(record_steps):
                    return True

                # Backtrack
                self._grid[row][col] = 0
                self._metrics.backtracks += 1

                if record_steps:
                    self._emit(
                        SolveStepType.BACKTRACK, row, col, digit,
                        previous_value=digit,
                        explanation=(
                            f"Backtracking: removing {digit} from Row {row + 1}, Col {col + 1}. "
                            f"No valid completion exists with {digit} here. "
                            f"Trying the next candidate."
                        ),
                    )

        self._metrics.dead_ends += 1
        self._depth -= 1

        if record_steps:
            self._emit(
                SolveStepType.DEAD_END, row, col, 0,
                explanation=(
                    f"Dead end at Row {row + 1}, Col {col + 1}: no digit 1–9 is valid here. "
                    f"Backtracking to the previous decision point."
                ),
            )

        return False

    def _solve_internal(self, record_steps: bool) -> bool:
        return self._backtrack(record_steps)
