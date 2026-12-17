"""Benchmark service — manages benchmark job lifecycle and execution."""

from __future__ import annotations

import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from app.models.benchmark import BenchmarkJob, JobStatus
from app.workers.benchmark_worker import run_job

# Module-level job registry: job_id -> BenchmarkJob
_jobs: dict[str, BenchmarkJob] = {}

# Module-level thread pool for running benchmark jobs asynchronously
_executor = ThreadPoolExecutor(max_workers=4)


def create_job(puzzle_id: int, repetitions: int = 5) -> str:
    """Create a new benchmark job and submit it for execution.

    Parameters
    ----------
    puzzle_id:
        The ID of the puzzle to benchmark.
    repetitions:
        Number of times each algorithm is run. Defaults to 5.

    Returns
    -------
    str
        The unique job ID for the newly created job.
    """
    job_id = str(uuid.uuid4())
    job = BenchmarkJob(
        job_id=job_id,
        puzzle_id=puzzle_id,
        repetitions=repetitions,
        status=JobStatus.pending,
        created_at=datetime.utcnow(),
    )
    _jobs[job_id] = job
    _executor.submit(run_job, job_id, _jobs)
    return job_id


def get_job(job_id: str) -> BenchmarkJob | None:
    """Return the job with the given job_id, or None if not found."""
    return _jobs.get(job_id)


def get_all_completed() -> list[BenchmarkJob]:
    """Return all jobs that have completed successfully."""
    return [job for job in _jobs.values() if job.status == JobStatus.completed]
