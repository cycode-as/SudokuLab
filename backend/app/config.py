import os
from pathlib import Path

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://localhost:3000"
    ).split(",")
    if origin.strip()
]

DATASET_PATH: Path = Path(__file__).parent / "data" / "puzzles.json"    