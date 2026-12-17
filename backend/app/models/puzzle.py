from enum import Enum
from typing import Optional

from pydantic import BaseModel


class Difficulty(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


class Puzzle(BaseModel):
    id: int
    difficulty: Difficulty
    grid: str  # 81-character string, '0' = empty


class SolveStepType(str, Enum):
    SELECT_CELL     = "SELECT_CELL"      # algorithm chose this cell to work on
    CHECK_CANDIDATE = "CHECK_CANDIDATE"  # testing whether a digit is valid
    TRY             = "TRY"              # attempting to place a digit
    PLACE           = "PLACE"            # digit confirmed/placed in cell
    BACKTRACK       = "BACKTRACK"        # removing a digit, retreating
    DEAD_END        = "DEAD_END"         # no candidates remain for cell
    SOLVED          = "SOLVED"           # puzzle complete


class SolveStep(BaseModel):
    step_type:      SolveStepType
    row:            int            # 0–8
    col:            int            # 0–8
    digit:          int            # 1–9, or 0 for SELECT_CELL/DEAD_END/SOLVED
    previous_value: int = 0        # value in cell before this step (for undo)
    explanation:    str = ""       # human-readable description of this step
    candidate_count: Optional[int] = None  # MRV: how many candidates the selected cell has


class Metrics(BaseModel):
    recursive_calls: int
    candidate_placements: int
    backtracks: int
    dead_ends: int
    candidate_checks: int
    max_recursion_depth: int
    execution_time: float  # seconds, via time.perf_counter()
