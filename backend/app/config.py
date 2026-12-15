from pathlib import Path

# CORS origins allowed to access the backend
CORS_ORIGINS: list[str] = [
    "http://localhost:5173",
    "http://localhost:3000",
]

# Path to the puzzle dataset JSON file
DATASET_PATH: Path = Path(__file__).parent / "data" / "puzzles.json"
