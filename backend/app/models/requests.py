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
