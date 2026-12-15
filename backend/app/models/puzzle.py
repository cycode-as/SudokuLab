from enum import Enum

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
    TRY = "TRY"
    PLACE = "PLACE"
    BACKTRACK = "BACKTRACK"
    DEAD_END = "DEAD_END"
    SOLVED = "SOLVED"


class SolveStep(BaseModel):
    step_type: SolveStepType
    row: int    # 0–8
    col: int    # 0–8
    digit: int  # 1–9, or 0 for BACKTRACK/DEAD_END/SOLVED


class Metrics(BaseModel):
    recursive_calls: int
    candidate_placements: int
    backtracks: int
    dead_ends: int
    candidate_checks: int
    max_recursion_depth: int
    execution_time: float  # seconds, via time.perf_counter()
