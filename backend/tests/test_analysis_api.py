"""API tests for the analysis router.

Covers:
  GET /api/analysis/summary    — empty when no completed jobs,
                                 non-empty list of aggregate stats after a completed job
  GET /api/analysis/comparison — empty when no completed jobs,
                                 comparison data with required keys after a completed job

Validates: Requirements 10.2
"""

import time

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import benchmark_service

client = TestClient(app)

VALID_PUZZLE_ID = 1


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
# GET /api/analysis/summary
# ---------------------------------------------------------------------------


class TestAnalysisSummary:
    """**Validates: Requirements 10.2**"""

    def test_no_completed_jobs_returns_200_with_empty_summary(self):
        """When the registry has no completed jobs the summary must be an empty list.

        We call the endpoint against a fresh isolated registry to avoid
        interference with other tests.
        """
        # Temporarily replace the internal job store with an empty one
        original_jobs = benchmark_service._jobs.copy()
        benchmark_service._jobs.clear()
        try:
            resp = client.get("/api/analysis/summary")
            assert resp.status_code == 200
            data = resp.json()
            assert data == {"summary": []}
        finally:
            benchmark_service._jobs.update(original_jobs)

    def test_after_completed_job_returns_200_with_non_empty_summary(
        self, completed_job_id
    ):
        resp = client.get("/api/analysis/summary")
        assert resp.status_code == 200
        data = resp.json()
        assert "summary" in data
        assert isinstance(data["summary"], list)
        assert len(data["summary"]) > 0

    def test_summary_items_have_required_fields(self, completed_job_id):
        resp = client.get("/api/analysis/summary")
        assert resp.status_code == 200
        for item in resp.json()["summary"]:
            for field in (
                "algorithm",
                "difficulty",
                "metric_name",
                "median",
                "average",
                "minimum",
                "maximum",
            ):
                assert field in item, f"Missing field {field!r} in summary item"


# ---------------------------------------------------------------------------
# GET /api/analysis/comparison
# ---------------------------------------------------------------------------


class TestAnalysisComparison:
    """**Validates: Requirements 10.2**"""

    def test_no_completed_jobs_returns_200_with_empty_comparison(self):
        original_jobs = benchmark_service._jobs.copy()
        benchmark_service._jobs.clear()
        try:
            resp = client.get("/api/analysis/comparison")
            assert resp.status_code == 200
            data = resp.json()
            assert data == {"comparison": []}
        finally:
            benchmark_service._jobs.update(original_jobs)

    def test_after_completed_job_returns_200_with_comparison_data(
        self, completed_job_id
    ):
        resp = client.get("/api/analysis/comparison")
        assert resp.status_code == 200
        data = resp.json()
        assert "comparison" in data
        assert isinstance(data["comparison"], list)
        assert len(data["comparison"]) > 0

    def test_comparison_items_have_required_keys(self, completed_job_id):
        resp = client.get("/api/analysis/comparison")
        assert resp.status_code == 200
        for item in resp.json()["comparison"]:
            for key in ("difficulty", "metric_name", "standard", "mrv"):
                assert key in item, f"Missing key {key!r} in comparison item"

    def test_comparison_standard_and_mrv_have_stat_fields(self, completed_job_id):
        resp = client.get("/api/analysis/comparison")
        assert resp.status_code == 200
        for item in resp.json()["comparison"]:
            for algo_key in ("standard", "mrv"):
                stats = item[algo_key]
                for stat in ("median", "average", "minimum", "maximum"):
                    assert stat in stats, (
                        f"Missing stat {stat!r} under {algo_key!r} in comparison item"
                    )
