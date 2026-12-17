from fastapi import APIRouter, HTTPException

from app.models.puzzle import Puzzle
from app.services import puzzle_service

router = APIRouter()


@router.get("/puzzles", response_model=list[Puzzle])
def get_all_puzzles() -> list[Puzzle]:
    """Return all 30 puzzles."""
    return puzzle_service.get_all()


@router.get("/puzzles/{id}", response_model=Puzzle)
def get_puzzle_by_id(id: int) -> Puzzle:
    """Return a single puzzle by id, or 404 if not found."""
    puzzle = puzzle_service.get_by_id(id)
    if puzzle is None:
        raise HTTPException(status_code=404, detail=f"Puzzle {id} not found")
    return puzzle
