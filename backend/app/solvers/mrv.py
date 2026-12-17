"""MRVSolver — backtracking solver using Minimum Remaining Values heuristic."""

from app.models.puzzle import SolveStepType
from app.solvers.base import SolverBase


class MRVSolver(SolverBase):
    """Solves a Sudoku puzzle using backtracking with the MRV heuristic.

    At each step the cell with the fewest legal candidates is chosen.
    Ties are broken by row-major position (top-left wins).
    """

    def _select_mrv_cell(self) -> tuple[tuple[int, int] | None, int]:
        """Return (best_cell, candidate_count).

        Scans all empty cells and picks the one with the fewest legal
        candidates. Each _get_candidates call increments candidate_checks.
        Returns (None, 0) when the board is full.
        """
        best_cell = None
        best_count = 10
        for r in range(9):
            for c in range(9):
                if self._grid[r][c] == 0:
                    count = len(self._get_candidates(r, c))
                    if count < best_count:
                        best_count = count
                        best_cell = (r, c)
        return best_cell, (best_count if best_cell is not None else 0)

    def _backtrack(self, record_steps: bool) -> bool:
        cell, candidate_count = self._select_mrv_cell()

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
                candidate_count=candidate_count,
                explanation=(
                    f"MRV selects Row {row + 1}, Col {col + 1} — "
                    f"it has the fewest legal candidates ({candidate_count}) "
                    f"among all empty cells. This minimises the search space."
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
                            f"It satisfies all constraints. MRV will re-evaluate "
                            f"remaining cells for the next step."
                        ),
                    )

                if self._backtrack(record_steps):
                    return True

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
