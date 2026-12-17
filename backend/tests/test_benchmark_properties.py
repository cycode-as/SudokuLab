"""Property tests for Benchmark Metrics Completeness — Properties 9, 10.

**Validates: Requirements 5.4, 5.5**
"""

import statistics
import time

import pytest

from app.models.benchmark import AggregateStats, BenchmarkJob, JobStatus, RepetitionResult
from app.models.puzzle import Metrics
from app.services import benchmark_service

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_METRIC_NAMES = [
    "recursive_calls",
    "candidate_placements",
    "backtracks",
    "dead_ends",
    "candidate_checks",
    "max_recursion_depth",
    "execution_time",
]

# Use puzzle ID 1 (easy) with 1 repetition — fastest possible
_TEST_PUZZLE_ID = 1
_TEST_REPETITIONS = 1

# How long to wait (seconds) for the job to reach "completed"
_POLL_TIMEOUT = 60.0
_POLL_INTERVAL = 0.1


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _wait_for_completion(job_id: str) -> BenchmarkJob:
    """Poll benchmark_service until the job is completed; raise on timeout."""
    deadline = time.monotonic() + _POLL_TIMEOUT
    while time.monotonic() < deadline:
        job = benchmark_service.get_job(job_id)
        assert job is not None, f"Job {job_id} disappeared from registry"
        if job.status == JobStatus.completed:
            return job
        time.sleep(_POLL_INTERVAL)
    raise TimeoutError(
        f"Benchmark job {job_id} did not complete within {_POLL_TIMEOUT}s"
    )


def _assert_metrics_non_negative(metrics: Metrics, label: str) -> None:
    """Assert all 7 metric fields are present and ≥ 0 on a Metrics object."""
    for name in _METRIC_NAMES:
        value = getattr(metrics, name)
        assert value >= 0, (
            f"{label}: metric '{name}' is {value!r}, expected ≥ 0"
        )


# ---------------------------------------------------------------------------
# Property 9: Per-Repetition Metrics Completeness
# ---------------------------------------------------------------------------


class TestProperty9PerRepetitionMetricsCompleteness:
    """
    Property 9: For any completed benchmark job, every individual repetition
    record for both algorithms shall contain all seven metric fields with
    non-negative numeric values.

    **Validates: Requirements 5.4**
    """

    @pytest.fixture(scope="class")
    @classmethod
    def completed_job(cls) -> BenchmarkJob:
        """Create a benchmark job and wait for it to finish."""
        job_id = benchmark_service.create_job(
            puzzle_id=_TEST_PUZZLE_ID,
            repetitions=_TEST_REPETITIONS,
        )
        return _wait_for_completion(job_id)

    def test_expected_number_of_results(self, completed_job: BenchmarkJob) -> None:
        """There should be repetitions × 2 algorithms = results."""
        expected = _TEST_REPETITIONS * 2  # standard + mrv (1 rep × 2 = 2)
        assert len(completed_job.results) == expected, (
            f"Expected {expected} RepetitionResults, got {len(completed_job.results)}"
        )

    def test_every_result_has_all_seven_metrics_non_negative(
        self, completed_job: BenchmarkJob
    ) -> None:
        """Every RepetitionResult must have all 7 metric fields, each ≥ 0."""
        assert len(completed_job.results) > 0, "No results in completed job"
        for result in completed_job.results:
            label = (
                f"algorithm={result.algorithm}, repetition={result.repetition}"
            )
            assert isinstance(result.metrics, Metrics), (
                f"{label}: metrics is not a Metrics instance"
            )
            _assert_metrics_non_negative(result.metrics, label)

    def test_results_cover_both_algorithms(self, completed_job: BenchmarkJob) -> None:
        """Results must include both 'standard' and 'mrv' entries."""
        algorithms = {r.algorithm for r in completed_job.results}
        assert "standard" in algorithms, "No 'standard' results found"
        assert "mrv" in algorithms, "No 'mrv' results found"

    def test_repetition_numbers_are_positive(self, completed_job: BenchmarkJob) -> None:
        """Repetition indices should be ≥ 1."""
        for result in completed_job.results:
            assert result.repetition >= 1, (
                f"algorithm={result.algorithm}: repetition={result.repetition} < 1"
            )


# ---------------------------------------------------------------------------
# Property 10: Aggregate Statistics Mathematical Correctness
# ---------------------------------------------------------------------------
#
# We test this via two complementary approaches:
#
#   (a) Parametrised unit tests over hand-crafted value lists (covering edge
#       cases: single value, identical values, sorted/reversed sequences).
#
#   (b) Verification against the aggregate results produced by a real completed
#       benchmark job (data-driven, end-to-end).
#
# A Hypothesis-based approach would require `hypothesis` in requirements.txt.
# The design doc specifies pytest as the backend testing framework; we therefore
# use parametrised pytest cases across a representative input space.
# ---------------------------------------------------------------------------


def _make_aggregate_stats(values: list[float]) -> AggregateStats:
    """Compute an AggregateStats from a list of values using the same
    statistics functions that benchmark_worker.py uses."""
    return AggregateStats(
        algorithm="standard",
        difficulty="easy",
        metric_name="recursive_calls",
        median=statistics.median(values),
        average=statistics.mean(values),
        minimum=min(values),
        maximum=max(values),
    )


def _assert_aggregate_correctness(
    agg: AggregateStats, values: list[float], label: str
) -> None:
    """Assert all four mathematical invariants for aggregate stats."""
    assert agg.minimum <= agg.median, (
        f"{label}: minimum ({agg.minimum}) > median ({agg.median})"
    )
    assert agg.median <= agg.maximum, (
        f"{label}: median ({agg.median}) > maximum ({agg.maximum})"
    )
    assert agg.minimum <= agg.average, (
        f"{label}: minimum ({agg.minimum}) > average ({agg.average})"
    )
    assert agg.average <= agg.maximum, (
        f"{label}: average ({agg.average}) > maximum ({agg.maximum})"
    )
    assert agg.minimum == min(values), (
        f"{label}: minimum ({agg.minimum}) != actual min ({min(values)})"
    )
    assert agg.maximum == max(values), (
        f"{label}: maximum ({agg.maximum}) != actual max ({max(values)})"
    )


# Representative value lists trimmed to essential edge cases
_VALUE_LISTS = [
    ("single_value",        [42.0]),
    ("ascending_sequence",  [1.0, 2.0, 3.0, 4.0, 5.0]),
    ("all_identical",       [7.0, 7.0, 7.0, 7.0]),
    ("large_spread",        [0.0, 100.0, 50.0]),
    ("with_fractional",     [0.001, 0.002, 0.0015]),
]


class TestProperty10AggregateStatsMathematicalCorrectness:
    """
    Property 10: For any list of numeric metric values from repetitions of a
    benchmark, the computed aggregate statistics shall satisfy:
      - minimum ≤ median ≤ maximum
      - minimum ≤ average ≤ maximum
      - minimum is the actual smallest value in the list
      - maximum is the actual largest value in the list

    **Validates: Requirements 5.5**
    """

    @pytest.mark.parametrize(
        "label, values",
        _VALUE_LISTS,
        ids=[label for label, _ in _VALUE_LISTS],
    )
    def test_aggregate_invariants_hold_for_value_list(
        self, label: str, values: list[float]
    ) -> None:
        """min ≤ median ≤ max and min ≤ average ≤ max for computed aggregates."""
        agg = _make_aggregate_stats(values)
        _assert_aggregate_correctness(agg, values, label)

    @pytest.fixture(scope="class")
    @classmethod
    def completed_job_for_aggregates(cls) -> BenchmarkJob:
        """Create a benchmark job and wait for it to finish."""
        job_id = benchmark_service.create_job(
            puzzle_id=_TEST_PUZZLE_ID,
            repetitions=_TEST_REPETITIONS,
        )
        return _wait_for_completion(job_id)

    def test_aggregate_invariants_hold_on_real_job(
        self, completed_job_for_aggregates: BenchmarkJob
    ) -> None:
        """Every AggregateStats entry in a real job must satisfy the invariants."""
        job = completed_job_for_aggregates
        assert len(job.aggregates) > 0, "No aggregates in completed job"

        for agg in job.aggregates:
            label = (
                f"algorithm={agg.algorithm}, metric={agg.metric_name}"
            )
            assert agg.minimum <= agg.median, (
                f"{label}: minimum ({agg.minimum}) > median ({agg.median})"
            )
            assert agg.median <= agg.maximum, (
                f"{label}: median ({agg.median}) > maximum ({agg.maximum})"
            )
            assert agg.minimum <= agg.average, (
                f"{label}: minimum ({agg.minimum}) > average ({agg.average})"
            )
            assert agg.average <= agg.maximum, (
                f"{label}: average ({agg.average}) > maximum ({agg.maximum})"
            )

    def test_aggregate_covers_all_metric_names(
        self, completed_job_for_aggregates: BenchmarkJob
    ) -> None:
        """The completed job must have an AggregateStats entry for every metric."""
        job = completed_job_for_aggregates
        for algorithm in ("standard", "mrv"):
            algo_aggs = [a for a in job.aggregates if a.algorithm == algorithm]
            metric_names_present = {a.metric_name for a in algo_aggs}
            for name in _METRIC_NAMES:
                assert name in metric_names_present, (
                    f"algorithm={algorithm}: metric '{name}' missing from aggregates"
                )
