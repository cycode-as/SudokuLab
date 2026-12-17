"""Analysis router — cross-job aggregate endpoints."""

from fastapi import APIRouter

from app.services import analysis_service

router = APIRouter(tags=["analysis"])


@router.get("/analysis/summary")
def get_summary():
    """Return aggregate statistics from all completed benchmark jobs."""
    summary = analysis_service.get_summary()
    return {"summary": [item.model_dump() for item in summary]}


@router.get("/analysis/comparison")
def get_comparison():
    """Return a side-by-side algorithm comparison per difficulty and metric."""
    comparison = analysis_service.get_comparison()
    return {"comparison": comparison}
