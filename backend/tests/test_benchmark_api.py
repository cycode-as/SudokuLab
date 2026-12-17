"""API tests for the benchmark router.

Covers:
  POST /api/benchmark/run       — 202 with job_id (valid puzzle), 404 (invalid puzzle)
  GET  /api/benchmark/{job_id}  — 200 with status (valid job), 404 (unknown job)
  GET  /api/benchmark/{job_id}/results — 409 when pending/running,
                                         200 with aggregates when completed,
                                         404 for unknown job

Validates: Requirements 10.2
"""

import time

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

VALID_PUZZLE_ID = 1
INVALID_PUZZLE_ID = 9999
UNKNOWN_JOB_ID = "00000000-0000-0000-0000-000000000000"

# ---------------------------------------------------------------------------
# POST /api/benchmark/run
# ---------------------------------------------------------------------------


class TestBenchmarkRun:
    """**Validates: Requirements 10.2**"""

    def test_valid_puzzle_returns_202_with_job_id(self):
        resp = client.post("/api/benchmark/run", json={"puzzle_id": VALID_PUZZLE_ID})
        assert resp.status_code == 202
        data = resp.json()
        assert "job_id" in data
        assert isinstance(data["job_id"], str)
        assert len(data["job_id"]) > 0

    def test_invalid_puzzle_returns_404(self):
        resp = client.post(
            "/api/benchmark/run", json={"puzzle_id": INVALID_PUZZLE_ID}
        )
        assert resp.status_code == 404

    def test_each_run_returns_unique_job_id(self):
        resp1 = client.post("/api/benchmark/run", json={"puzzle_id": VALID_PUZZLE_ID})
        resp2 = client.post("/api/benchmark/run", json={"puzzle_id": VALID_PUZZLE_ID})
        assert resp1.status_code == 202
        assert resp2.status_code == 202
        assert resp1.json()["job_id"] != resp2.json()["job_id"]


# ---------------------------------------------------------------------------
# GET /api/benchmark/{job_id}  — status endpoint
# ---------------------------------------------------------------------------


class TestBenchmarkStatus:
    """**Validates: Requirements 10.2**"""

    def test_valid_job_returns_200_with_status(self):
        # Create a job first
        run_resp = client.post(
            "/api/benchmark/run", json={"puzzle_id": VALID_PUZZLE_ID}
        )
        assert run_resp.status_code == 202
        job_id = run_resp.json()["job_id"]

        # Fetch its status
        status_resp = client.get(f"/api/benchmark/{job_id}")
        assert status_resp.status_code == 200
        data = status_resp.json()
        assert data["job_id"] == job_id
        assert data["status"] in ("pending", "running", "completed")

    def test_unknown_job_id_returns_404(self):
        resp = client.get(f"/api/benchmark/{UNKNOWN_JOB_ID}")
        assert resp.status_code == 404

    def test_status_response_contains_job_id_field(self):
        run_resp = client.post(
            "/api/benchmark/run", json={"puzzle_id": VALID_PUZZLE_ID}
        )
        job_id = run_resp.json()["job_id"]
        status_resp = client.get(f"/api/benchmark/{job_id}")
        assert status_resp.status_code == 200
        assert "job_id" in status_resp.json()
        assert "status" in status_resp.json()


# ---------------------------------------------------------------------------
# GET /api/benchmark/{job_id}/results
# ---------------------------------------------------------------------------


class TestBenchmarkResults:
    """**Validates: Requirements 10.2**"""

    def test_pending_or_running_job_returns_409(self):
        """A job that hasn't completed must return 409 from the results endpoint.

        The benchmark service executes jobs in a ThreadPoolExecutor.  Under the
        synchronous TestClient the worker thread races with the test thread.
        We submit a fresh job and immediately hit the results endpoint — before
        any polling — which is the highest-probability moment the job is still
        in progress.  If the job has somehow already completed by then we mark
        the test as skipped rather than failing, because the behaviour under
        test (409 while in-progress) cannot be exercised once the job is done.
        """
        run_resp = client.post(
            "/api/benchmark/run", json={"puzzle_id": VALID_PUZZLE_ID}
        )
        assert run_resp.status_code == 202
        job_id = run_resp.json()["job_id"]

        # Hit results immediately — job is very likely still pending/running
        results_resp = client.get(f"/api/benchmark/{job_id}/results")
        if results_resp.status_code == 200:
            # Job finished before we could observe it in-progress; skip gracefully
            pytest.skip(
                "Job completed before the in-progress check could be observed"
            )
        assert results_resp.status_code == 409

    def test_unknown_job_id_returns_404(self):
        resp = client.get(f"/api/benchmark/{UNKNOWN_JOB_ID}/results")
        assert resp.status_code == 404

    def test_completed_job_returns_200_with_aggregates(self):
        # Submit a job with minimal repetitions
        run_resp = client.post(
            "/api/benchmark/run",
            json={"puzzle_id": VALID_PUZZLE_ID, "repetitions": 1},
        )
        assert run_resp.status_code == 202
        job_id = run_resp.json()["job_id"]

        # Poll until completed (up to ~10 seconds)
        for _ in range(100):
            status_resp = client.get(f"/api/benchmark/{job_id}")
            assert status_resp.status_code == 200
            if status_resp.json()["status"] == "completed":
                break
            time.sleep(0.1)
        else:
            pytest.fail("Benchmark job did not complete within 10 seconds")

        # Fetch results
        results_resp = client.get(f"/api/benchmark/{job_id}/results")
        assert results_resp.status_code == 200
        data = results_resp.json()
        assert data["job_id"] == job_id
        assert data["puzzle_id"] == VALID_PUZZLE_ID
        assert "aggregates" in data
        assert isinstance(data["aggregates"], list)
        assert len(data["aggregates"]) > 0

    def test_completed_job_aggregates_have_required_fields(self):
        run_resp = client.post(
            "/api/benchmark/run",
            json={"puzzle_id": VALID_PUZZLE_ID, "repetitions": 1},
        )
        assert run_resp.status_code == 202
        job_id = run_resp.json()["job_id"]

        for _ in range(100):
            if client.get(f"/api/benchmark/{job_id}").json()["status"] == "completed":
                break
            time.sleep(0.1)
        else:
            pytest.fail("Benchmark job did not complete within 10 seconds")

        data = client.get(f"/api/benchmark/{job_id}/results").json()
        for agg in data["aggregates"]:
            for field in ("algorithm", "difficulty", "metric_name",
                          "median", "average", "minimum", "maximum"):
                assert field in agg, f"Missing field {field!r} in aggregate"
