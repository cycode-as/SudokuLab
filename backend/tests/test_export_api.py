"""API tests for the export router.

Covers:
  POST /api/export/csv — header-only CSV when no completed jobs,
                         CSV with data rows and all required column headers
                         after a completed job

Validates: Requirements 10.2
"""

import io
import csv
import time

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import benchmark_service

client = TestClient(app)

VALID_PUZZLE_ID = 1

_REQUIRED_COLUMNS = [
    "puzzle_id",
    "difficulty",
    "algorithm",
    "repetition",
    "recursive_calls",
    "candidate_placements",
    "backtracks",
    "dead_ends",
    "candidate_checks",
    "max_recursion_depth",
    "execution_time",
]


def _wait_for_completion(job_id: str, timeout: float = 30.0) -> None:
    """Poll the benchmark status endpoint until the job is completed."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        resp = client.get(f"/api/benchmark/{job_id}")
        assert resp.status_code == 200
        if resp.json()["status"] == "completed":
            return
        time.sleep(0.2)
    pytest.fail(f"Benchmark job {job_id} did not complete within {timeout}s")


@pytest.fixture(scope="module")
def completed_job_id():
    """Create and wait for a completed benchmark job once per module."""
    job_id = benchmark_service.create_job(VALID_PUZZLE_ID, repetitions=1)
    _wait_for_completion(job_id)
    return job_id


# ---------------------------------------------------------------------------
# POST /api/export/csv
# ---------------------------------------------------------------------------


class TestExportCsv:
    """**Validates: Requirements 10.2**"""

    def test_no_completed_jobs_returns_200_with_text_csv_content_type(self):
        original_jobs = benchmark_service._jobs.copy()
        benchmark_service._jobs.clear()
        try:
            resp = client.post("/api/export/csv")
            assert resp.status_code == 200
            assert "text/csv" in resp.headers.get("content-type", "")
        finally:
            benchmark_service._jobs.update(original_jobs)

    def test_no_completed_jobs_returns_header_only_csv(self):
        original_jobs = benchmark_service._jobs.copy()
        benchmark_service._jobs.clear()
        try:
            resp = client.post("/api/export/csv")
            assert resp.status_code == 200
            reader = csv.reader(io.StringIO(resp.text))
            rows = list(reader)
            # Only the header row should be present
            assert len(rows) == 1, (
                f"Expected header-only CSV (1 row), got {len(rows)} rows"
            )
            assert rows[0] == _REQUIRED_COLUMNS
        finally:
            benchmark_service._jobs.update(original_jobs)

    def test_after_completed_job_returns_200(self, completed_job_id):
        resp = client.post("/api/export/csv")
        assert resp.status_code == 200

    def test_after_completed_job_has_text_csv_content_type(self, completed_job_id):
        resp = client.post("/api/export/csv")
        assert "text/csv" in resp.headers.get("content-type", "")

    def test_after_completed_job_csv_has_all_required_column_headers(
        self, completed_job_id
    ):
        resp = client.post("/api/export/csv")
        assert resp.status_code == 200
        reader = csv.reader(io.StringIO(resp.text))
        rows = list(reader)
        assert len(rows) >= 1, "Response CSV is completely empty"
        header = rows[0]
        for col in _REQUIRED_COLUMNS:
            assert col in header, f"Required column {col!r} missing from CSV header"

    def test_after_completed_job_csv_contains_data_rows(self, completed_job_id):
        resp = client.post("/api/export/csv")
        assert resp.status_code == 200
        reader = csv.reader(io.StringIO(resp.text))
        rows = list(reader)
        # Expect header + at least one data row
        assert len(rows) > 1, (
            f"Expected data rows in CSV after a completed job, got only {len(rows)} row(s)"
        )

    def test_after_completed_job_data_rows_have_correct_column_count(
        self, completed_job_id
    ):
        resp = client.post("/api/export/csv")
        assert resp.status_code == 200
        reader = csv.reader(io.StringIO(resp.text))
        rows = list(reader)
        expected_columns = len(_REQUIRED_COLUMNS)
        for i, row in enumerate(rows):
            assert len(row) == expected_columns, (
                f"Row {i} has {len(row)} columns, expected {expected_columns}"
            )
