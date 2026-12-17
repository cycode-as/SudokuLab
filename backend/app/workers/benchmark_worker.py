"""Benchmark worker — runs solver repetitions and computes aggregate stats."""

import statistics

from app.models.benchmark import AggregateStats, BenchmarkJob, JobStatus, RepetitionResult
from app.models.puzzle import Metrics
from app.services import puzzle_service
from app.solvers.mrv import MRVSolver
from app.solvers.standard import StandardSolver

# The 7 metric names tracked for each algorithm run.
_METRIC_NAMES = [
    "recursive_calls",
    "candidate_placements",
    "backtracks",
    "dead_ends",
    "candidate_checks",
    "max_recursion_depth",
    "execution_time",
]

_ALGORITHMS = ["standard", "mrv"]


def _make_solver(algorithm: str):
    """Return a fresh solver instance for the given algorithm name."""
    if algorithm == "standard":
        return StandardSolver()
    if algorithm == "mrv":
        return MRVSolver()
    raise ValueError(f"Unknown algorithm: {algorithm!r}")


def _metrics_value(metrics: Metrics, metric_name: str) -> float:
    """Extract a single metric value by name from a Metrics object."""
    return float(getattr(metrics, metric_name))


def _compute_aggregates(
    results: list[RepetitionResult],
    algorithm: str,
    difficulty: str,
) -> list[AggregateStats]:
    """Compute AggregateStats for each metric for a single algorithm."""
    algo_results = [r for r in results if r.algorithm == algorithm]
    aggregates: list[AggregateStats] = []

    for metric_name in _METRIC_NAMES:
        values = [_metrics_value(r.metrics, metric_name) for r in algo_results]
        aggregates.append(
            AggregateStats(
                algorithm=algorithm,
                difficulty=difficulty,
                metric_name=metric_name,
                median=statistics.median(values),
                average=statistics.mean(values),
                minimum=min(values),
                maximum=max(values),
            )
        )

    return aggregates


def run_job(job_id: str, jobs: dict) -> None:
    """Run a benchmark job in-process.

    Parameters
    ----------
    job_id:
        The ID of the job to run.  Used to look up the job in *jobs*.
    jobs:
        Shared dict mapping job_id → BenchmarkJob.  Updated in-place so the
        calling service can observe status transitions and results.
    """
    job: BenchmarkJob = jobs[job_id]

    # Transition to running
    job.status = JobStatus.running

    # Look up the puzzle
    puzzle = puzzle_service.get_by_id(job.puzzle_id)
    if puzzle is None:
        raise ValueError(f"Puzzle {job.puzzle_id} not found")

    puzzle_grid = puzzle.grid
    difficulty = puzzle.difficulty.value

    # Run each algorithm for the requested number of repetitions
    for algorithm in _ALGORITHMS:
        for rep in range(1, job.repetitions + 1):
            solver = _make_solver(algorithm)
            _solution, metrics, _steps = solver.solve(puzzle_grid, record_steps=False)
            job.results.append(
                RepetitionResult(
                    repetition=rep,
                    algorithm=algorithm,
                    metrics=metrics,
                )
            )

    # Compute aggregate stats for each algorithm
    for algorithm in _ALGORITHMS:
        job.aggregates.extend(
            _compute_aggregates(job.results, algorithm, difficulty)
        )

    # Transition to completed
    job.status = JobStatus.completed
