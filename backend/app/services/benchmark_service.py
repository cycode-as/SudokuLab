
"""Benchmark service with persistent JSON storage."""

from __future__ import annotations

import json
import logging
import os
import tempfile
import uuid

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from threading import RLock

from app.models.benchmark import BenchmarkJob, JobStatus
from app.workers.benchmark_worker import run_job

logger = logging.getLogger(__name__)

# backend/data/benchmark_results.json
STORAGE_FILE = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "benchmark_results.json"
)

_jobs: dict[str, BenchmarkJob] = {}

_executor = ThreadPoolExecutor(max_workers=4)

_storage_lock = RLock()


def load_persisted_jobs() -> int:
    """Restore previously completed benchmark jobs."""
    with _storage_lock:
        if not STORAGE_FILE.exists():
            logger.info("No previous benchmark history found.")
            return 0

        try:
            data = json.loads(STORAGE_FILE.read_text(encoding="utf-8"))

            if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
                raise ValueError("Invalid benchmark JSON structure.")

            restored = 0

            for item in data["jobs"]:
                job = BenchmarkJob.model_validate(item)

                if job.status == JobStatus.completed:
                    _jobs[job.job_id] = job
                    restored += 1

            logger.info("Restored %d completed benchmark jobs.", restored)
            return restored

        except Exception as exc:
            # Never overwrite a file that could contain recoverable data.
            logger.exception("Failed to restore benchmark history.")
            raise RuntimeError(
                f"Could not load benchmark history: {STORAGE_FILE}"
            ) from exc


def _save_completed_jobs() -> None:
    """Atomically save all completed benchmark jobs."""
    with _storage_lock:
        completed_jobs = [
            job.model_dump(mode="json")
            for job in _jobs.values()
            if job.status == JobStatus.completed
        ]

        STORAGE_FILE.parent.mkdir(parents=True, exist_ok=True)

        payload = {
            "version": 1,
            "updated_at": datetime.utcnow().isoformat(),
            "jobs": completed_jobs,
        }

        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=STORAGE_FILE.parent,
                suffix=".tmp",
                delete=False,
            ) as temp_file:
                temp_path = Path(temp_file.name)

                json.dump(
                    payload,
                    temp_file,
                    indent=2,
                    ensure_ascii=False,
                )

                temp_file.flush()
                os.fsync(temp_file.fileno())

            os.replace(temp_path, STORAGE_FILE)

            logger.info(
                "Saved %d completed benchmark jobs.",
                len(completed_jobs),
            )

        finally:
            if temp_path is not None and temp_path.exists():
                temp_path.unlink()


def _execute_job(job_id: str) -> None:
    """Execute a benchmark and persist it after completion."""
    logger.info("Starting benchmark job: %s", job_id)

    try:
        run_job(job_id, _jobs)

        job = _jobs.get(job_id)

        if job is not None and job.status == JobStatus.completed:
            _save_completed_jobs()

            logger.info(
                "Benchmark completed and saved: job=%s puzzle=%s",
                job_id,
                job.puzzle_id,
            )

    except Exception:
        logger.exception("Benchmark execution failed: %s", job_id)


def create_job(puzzle_id: int, repetitions: int = 5) -> str:
    """Create and asynchronously execute a benchmark job."""
    job_id = str(uuid.uuid4())

    job = BenchmarkJob(
        job_id=job_id,
        puzzle_id=puzzle_id,
        repetitions=repetitions,
        status=JobStatus.pending,
        created_at=datetime.utcnow(),
    )

    _jobs[job_id] = job

    logger.info(
        "Benchmark queued: job=%s puzzle=%s repetitions=%s",
        job_id,
        puzzle_id,
        repetitions,
    )

    _executor.submit(_execute_job, job_id)

    return job_id


def get_job(job_id: str) -> BenchmarkJob | None:
    """Get a benchmark job by ID."""
    return _jobs.get(job_id)


def get_all_completed() -> list[BenchmarkJob]:
    """Return all completed benchmark jobs."""
    return [
        job
        for job in _jobs.values()
        if job.status == JobStatus.completed
    ]
