import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import CORS_ORIGINS
from app.routers import analysis, benchmark, export, puzzles, solver

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup — importing puzzle_service triggers schema validation and
    # unique-solution verification for all 30 puzzles.  Any failure raises
    # RuntimeError before the server accepts requests.
    import app.services.puzzle_service  # noqa: F401  (side-effect import)
    logger.info("Puzzle dataset validated: 30 puzzles loaded.")
    yield
    # Shutdown hook (reserved for future cleanup)


app = FastAPI(title="SudokuLab API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(puzzles.router, prefix="/api")
app.include_router(solver.router, prefix="/api")
app.include_router(benchmark.router, prefix="/api")
app.include_router(analysis.router, prefix="/api")
app.include_router(export.router, prefix="/api")


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Always return HTTP exceptions as JSON, never HTML."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )
