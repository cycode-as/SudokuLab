"""Export router — provides CSV download of all completed benchmark results."""

from __future__ import annotations

import csv
import io

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.services import benchmark_service, puzzle_service

router = APIRouter(tags=["export"])

_CSV_COLUMNS = [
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


@router.post("/export/csv")
def export_csv() -> StreamingResponse:
    """Return all completed benchmark results as a CSV file download.

    Returns a header-only CSV when no completed jobs exist.
    """
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(_CSV_COLUMNS)

    for job in benchmark_service.get_all_completed():
        puzzle = puzzle_service.get_by_id(job.puzzle_id)
        difficulty = puzzle.difficulty.value if puzzle else ""

        for result in job.results:
            m = result.metrics
            writer.writerow([
                job.puzzle_id,
                difficulty,
                result.algorithm,
                result.repetition,
                m.recursive_calls,
                m.candidate_placements,
                m.backtracks,
                m.dead_ends,
                m.candidate_checks,
                m.max_recursion_depth,
                m.execution_time,
            ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="sudokulab_results.csv"'},
    )
