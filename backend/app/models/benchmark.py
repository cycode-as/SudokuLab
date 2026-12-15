from datetime import datetime
from enum import Enum

from pydantic import BaseModel

from app.models.puzzle import Metrics


class JobStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"


class RepetitionResult(BaseModel):
    repetition: int
    algorithm: str
    metrics: Metrics


class AggregateStats(BaseModel):
    algorithm: str
    difficulty: str
    metric_name: str
    median: float
    average: float
    minimum: float
    maximum: float


class BenchmarkJob(BaseModel):
    job_id: str
    puzzle_id: int
    repetitions: int
    status: JobStatus
    created_at: datetime
    results: list[RepetitionResult] = []
    aggregates: list[AggregateStats] = []
