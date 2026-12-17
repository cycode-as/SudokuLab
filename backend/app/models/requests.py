from typing import Literal, Optional

from pydantic import BaseModel

from app.models.benchmark import AggregateStats, JobStatus
from app.models.puzzle import Metrics, SolveStep


class ValidateRequest(BaseModel):
    grid: str


class ValidateResponse(BaseModel):
    valid: bool
    solution_count: int
    detail: str = ""


class SolveRequest(BaseModel):
    grid: str
    algorithm: Literal["standard", "mrv"]


class SolveResponse(BaseModel):
    solved: bool
    grid: Optional[str]
    metrics: Metrics


class VisualizeRequest(BaseModel):
    grid: str
    algorithm: str
    detail_level: Literal["key", "full"] = "key"
    # "key"  — SELECT_CELL, PLACE, BACKTRACK, DEAD_END, SOLVED  (~8× fewer steps)
    # "full" — every CHECK_CANDIDATE step included as well


class VisualizeResponse(BaseModel):
    steps: list[SolveStep]
    metrics: Metrics


class CheckCellRequest(BaseModel):
    """Check whether a specific digit is correct for a given cell."""
    grid: str        # 81-char original puzzle grid
    row: int         # 0–8
    col: int         # 0–8
    digit: int       # 1–9


class CheckCellResponse(BaseModel):
    correct: bool
    # digit is NOT returned to avoid leaking the full solution


class HintRequest(BaseModel):
    """Return the correct digit for a single empty cell."""
    grid: str        # 81-char original puzzle grid (clues only, zeros for empty)
    row: int         # 0–8
    col: int         # 0–8


class HintResponse(BaseModel):
    digit: int       # 1–9


class BenchmarkRunRequest(BaseModel):
    puzzle_id: int
    repetitions: int = 5


class BenchmarkRunResponse(BaseModel):
    job_id: str


class BenchmarkStatusResponse(BaseModel):
    job_id: str
    status: JobStatus


class BenchmarkResultsResponse(BaseModel):
    job_id: str
    puzzle_id: int
    aggregates: list[AggregateStats]
