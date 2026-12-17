from fastapi import APIRouter, HTTPException

from app.models.benchmark import JobStatus
from app.models.requests import (
    BenchmarkResultsResponse,
    BenchmarkRunRequest,
    BenchmarkRunResponse,
    BenchmarkStatusResponse,
)
from app.services import benchmark_service, puzzle_service

router = APIRouter()


@router.post("/benchmark/run", response_model=BenchmarkRunResponse, status_code=202)
def run_benchmark(body: BenchmarkRunRequest) -> BenchmarkRunResponse:
    """Start a benchmark job for the given puzzle and return a job ID."""
    puzzle = puzzle_service.get_by_id(body.puzzle_id)
    if puzzle is None:
        raise HTTPException(status_code=404, detail=f"Puzzle {body.puzzle_id} not found")

    job_id = benchmark_service.create_job(body.puzzle_id, body.repetitions)
    return BenchmarkRunResponse(job_id=job_id)


@router.get("/benchmark/{job_id}", response_model=BenchmarkStatusResponse)
def get_benchmark_status(job_id: str) -> BenchmarkStatusResponse:
    """Return the current status of a benchmark job."""
    job = benchmark_service.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    return BenchmarkStatusResponse(job_id=job.job_id, status=job.status)


@router.get("/benchmark/{job_id}/results", response_model=BenchmarkResultsResponse)
def get_benchmark_results(job_id: str) -> BenchmarkResultsResponse:
    """Return aggregated results for a completed benchmark job."""
    job = benchmark_service.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    if job.status in (JobStatus.pending, JobStatus.running):
        raise HTTPException(
            status_code=409, detail=f"Job {job_id} is still in progress"
        )

    return BenchmarkResultsResponse(
        job_id=job.job_id,
        puzzle_id=job.puzzle_id,
        aggregates=job.aggregates,
    )
