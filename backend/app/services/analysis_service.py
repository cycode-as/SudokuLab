"""Analysis service — cross-job aggregation for the analysis endpoints."""

from __future__ import annotations

from app.models.benchmark import AggregateStats
from app.services import benchmark_service


def get_summary() -> list[AggregateStats]:
    """Return all aggregate statistics from every completed benchmark job.

    Each AggregateStats entry already contains algorithm, difficulty,
    metric_name, median, average, minimum, and maximum — so the flat list
    is all the grouping the summary endpoint needs.

    Returns an empty list when no completed jobs exist.
    """
    completed_jobs = benchmark_service.get_all_completed()
    result: list[AggregateStats] = []
    for job in completed_jobs:
        result.extend(job.aggregates)
    return result


def get_comparison() -> list[dict]:
    """Return a side-by-side comparison of Standard vs MRV per difficulty/metric.

    Each element has the shape::

        {
            "difficulty":  str,
            "metric_name": str,
            "standard":    {"median": float, "average": float,
                            "minimum": float, "maximum": float},
            "mrv":         {"median": float, "average": float,
                            "minimum": float, "maximum": float},
        }

    Pairs are built from the flat aggregates returned by :func:`get_summary`.
    Only rows that have entries for *both* algorithms are included; this
    naturally handles partially-completed data or jobs where only one
    algorithm ran.

    Returns an empty list when no completed jobs exist.
    """
    all_aggregates = get_summary()
    if not all_aggregates:
        return []

    # Index aggregates by (difficulty, metric_name, algorithm)
    index: dict[tuple[str, str, str], AggregateStats] = {}
    for agg in all_aggregates:
        key = (agg.difficulty, agg.metric_name, agg.algorithm)
        # Last write wins when multiple jobs cover the same (difficulty, metric,
        # algorithm) combination.  For a richer merge (e.g. re-aggregation),
        # a future enhancement could pool values across jobs; for the current
        # spec a flat list of job aggregates is sufficient.
        index[key] = agg

    # Collect all (difficulty, metric_name) pairs present in the data
    pairs: set[tuple[str, str]] = {
        (agg.difficulty, agg.metric_name) for agg in all_aggregates
    }

    comparison: list[dict] = []
    for difficulty, metric_name in sorted(pairs):
        standard_agg = index.get((difficulty, metric_name, "standard"))
        mrv_agg = index.get((difficulty, metric_name, "mrv"))

        if standard_agg is None or mrv_agg is None:
            # Skip incomplete pairs
            continue

        def _stats(a: AggregateStats) -> dict:
            return {
                "median":  a.median,
                "average": a.average,
                "minimum": a.minimum,
                "maximum": a.maximum,
            }

        comparison.append(
            {
                "difficulty":  difficulty,
                "metric_name": metric_name,
                "standard":    _stats(standard_agg),
                "mrv":         _stats(mrv_agg),
            }
        )

    return comparison
