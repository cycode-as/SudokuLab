
"""Analysis service — aggregates benchmark repetitions across puzzles."""

from __future__ import annotations

import statistics
from collections import defaultdict

from app.models.benchmark import AggregateStats
from app.services import benchmark_service, puzzle_service


_METRIC_NAMES = [
    "recursive_calls",
    "candidate_placements",
    "backtracks",
    "dead_ends",
    "candidate_checks",
    "max_recursion_depth",
    "execution_time",
]


def get_summary() -> list[AggregateStats]:
    """Aggregate raw benchmark repetitions across all completed puzzles.

    Each result combines all repetitions from all completed puzzles
    belonging to the same difficulty and algorithm.
    """
    completed_jobs = benchmark_service.get_all_completed()

    # (difficulty, algorithm, metric) -> raw measured values
    grouped_values: dict[tuple[str, str, str], list[float]] = defaultdict(list)

    for job in completed_jobs:
        puzzle = puzzle_service.get_by_id(job.puzzle_id)
        if puzzle is None:
            continue

        difficulty = puzzle.difficulty.value

        for result in job.results:
            for metric_name in _METRIC_NAMES:
                value = float(getattr(result.metrics, metric_name))
                key = (difficulty, result.algorithm, metric_name)
                grouped_values[key].append(value)

    summary: list[AggregateStats] = []

    for (difficulty, algorithm, metric_name), values in sorted(
        grouped_values.items()
    ):
        if not values:
            continue

        summary.append(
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

    return summary


def get_comparison() -> list[dict]:
    """Return Standard vs MRV statistics for every difficulty and metric."""
    all_aggregates = get_summary()

    index = {
        (item.difficulty, item.metric_name, item.algorithm): item
        for item in all_aggregates
    }

    pairs = {
        (item.difficulty, item.metric_name)
        for item in all_aggregates
    }

    comparison = []

    for difficulty, metric_name in sorted(pairs):
        standard = index.get((difficulty, metric_name, "standard"))
        mrv = index.get((difficulty, metric_name, "mrv"))

        if standard is None or mrv is None:
            continue

        def stats(item: AggregateStats) -> dict:
            return {
                "median": item.median,
                "average": item.average,
                "minimum": item.minimum,
                "maximum": item.maximum,
            }

        comparison.append({
            "difficulty": difficulty,
            "metric_name": metric_name,
            "standard": stats(standard),
            "mrv": stats(mrv),
        })

    return comparison