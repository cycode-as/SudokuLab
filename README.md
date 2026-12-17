# SudokuLab

A Design and Analysis of Algorithms (DAA) course project that compares **Standard Recursive Backtracking** versus **MRV-optimized Backtracking** on a dataset of 30 Sudoku puzzles across three difficulty levels.

---

## Research Objective

The goal is to experimentally measure how the Minimum Remaining Values (MRV) heuristic affects search efficiency in a constraint-satisfaction problem. Both algorithms solve the same 30 puzzles; seven metrics are collected per solve and aggregated across five repetitions, producing median, average, minimum, and maximum values for rigorous statistical comparison.

---

## Project Structure

```
DAA_Project/
├── backend/          # Python 3.12 FastAPI — all solver logic and API endpoints
│   ├── app/
│   │   ├── data/puzzles.json        # 30 verified Sudoku puzzles
│   │   ├── solvers/                 # Standard and MRV backtracking implementations
│   │   ├── routers/                 # FastAPI route handlers
│   │   ├── services/                # Business logic (puzzle, benchmark, analysis)
│   │   └── workers/                 # Background benchmark worker
│   └── tests/                       # Pytest test suite
└── frontend/         # React 18 + TypeScript — four-page SPA
    ├── src/
    │   ├── pages/                   # Dashboard, Solver, Analysis, Reports
    │   ├── components/              # SudokuGrid, VisualizationPlayer, Charts, etc.
    │   └── hooks/                   # useVisualization, useBenchmarkPoller
    └── tests/                       # Vitest test suite
```

---

## Algorithm Descriptions

### Standard Recursive Backtracking

Selects the next empty cell in **row-major order** (left to right, top to bottom) and tries each digit 1–9 in sequence. If a digit causes a conflict, the algorithm backtracks to the previous cell and tries the next digit. This continues until the board is filled (success) or all options are exhausted (failure).

**Pseudocode:**

```
function STANDARD-BACKTRACK(grid):
    cell ← next empty cell in row-major order
    if no empty cell exists:
        return SOLVED

    (row, col) ← cell
    for digit in 1..9:
        if digit is valid at (row, col):
            grid[row][col] ← digit
            if STANDARD-BACKTRACK(grid) = SOLVED:
                return SOLVED
            grid[row][col] ← 0   # backtrack
    return FAILED
```

### MRV (Minimum Remaining Values) Backtracking

At each recursive step, selects the empty cell with the **fewest legal candidate digits** rather than the next cell in order. This targets the most constrained cell first, pruning many branches early. Ties are broken by row-major position.

**Pseudocode:**

```
function MRV-BACKTRACK(grid):
    cell ← empty cell with fewest legal candidates (row-major tie-break)
    if no empty cell exists:
        return SOLVED

    (row, col) ← cell
    for digit in candidates(row, col):
        if digit is valid at (row, col):
            grid[row][col] ← digit
            if MRV-BACKTRACK(grid) = SOLVED:
                return SOLVED
            grid[row][col] ← 0   # backtrack
    return FAILED
```

The key difference: MRV pays an up-front cost to scan all empty cells and count their candidates before each placement, but this investment typically collapses the effective search tree dramatically, especially on medium and hard puzzles.

---

## Complexity Analysis

### Time Complexity

| Algorithm | Worst-Case Time |
|-----------|----------------|
| Standard Backtracking | O(9^n) |
| MRV Backtracking | O(9^n) worst case; significantly lower in practice |

Where **n** is the number of empty cells in the puzzle.

**Standard Backtracking** has a worst-case of O(9^n) because, without any heuristic guidance, the algorithm may try all 9 digits at every empty cell before finding or ruling out a solution.

**MRV Backtracking** shares the same theoretical worst-case — no heuristic can eliminate exponential backtracking in degenerate cases — but reduces the **effective branching factor** in practice. By always choosing the most constrained cell first, MRV frequently picks cells with only 1–3 legal candidates instead of up to 9. This shrinks the branching factor from the theoretical maximum of 9 toward the actual average, which for typical Sudoku puzzles is 2–4. The result is a search tree that may be orders of magnitude smaller than the worst case, particularly on harder, more constrained puzzles.

**MRV also exhibits a "fail-fast" effect**: a cell with zero remaining candidates is detected immediately (before any digit is tried), triggering a backtrack earlier than Standard would reach the same dead end. This avoids wasted work along provably fruitless branches.

### Space Complexity

Both algorithms use **O(n)** stack space for the recursion depth, where n ≤ 81. The in-place grid modification means no additional board copies are needed. MRV uses O(81) = O(1) additional space for its candidate-count scan per step.

---

## Benchmark Methodology

### Dataset

30 Sudoku puzzles stored in `backend/app/data/puzzles.json`:

| Difficulty | Puzzle IDs | Count |
|------------|-----------|-------|
| Easy       | 1–10      | 10    |
| Medium     | 11–20     | 10    |
| Hard       | 21–30     | 10    |

All 30 puzzles are verified at application startup to have exactly one unique solution. Any puzzle with zero or multiple solutions causes the backend to refuse to start.

### Repetition Count

Each algorithm is run **5 times** per puzzle (default; configurable via the `repetitions` field in `POST /api/benchmark/run`). Repetitions eliminate timing noise from OS scheduling and JIT warm-up effects.

### Metrics Collected

Seven metrics are recorded for every individual solve:

| Metric | Description |
|--------|-------------|
| `recursive_calls` | Number of times the backtrack function is invoked |
| `candidate_placements` | Number of times a digit is placed in a cell |
| `backtracks` | Number of times a digit is removed and the solver retreats |
| `dead_ends` | Number of cells where no candidate digit was valid |
| `candidate_checks` | Total number of digit–cell validity tests performed |
| `max_recursion_depth` | Deepest recursion level reached during the solve |
| `execution_time` | Wall-clock time in seconds, measured with `time.perf_counter()` |

### Aggregate Statistics

For each metric, across the 5 repetitions per algorithm per puzzle, four aggregate values are computed:

- **Median** — middle value; robust to outliers (`statistics.median`)
- **Average** — arithmetic mean (`statistics.mean`)
- **Minimum** — fastest/cheapest single run
- **Maximum** — slowest/most expensive single run

Results are further grouped by difficulty level (easy / medium / hard) for cross-difficulty trend analysis.

---

## Running Locally

### Prerequisites

- Python 3.12+
- Node.js 18+ and npm

### Backend

```bash
# From the project root
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API server starts at `http://localhost:8000`. Interactive API docs are available at `http://localhost:8000/docs`.

### Frontend

```bash
# From the project root (in a separate terminal)
cd frontend
npm install
npm run dev
```

The development server starts at `http://localhost:5173`. It proxies all `/api/*` requests to the backend at `http://localhost:8000`, so no CORS configuration is needed during development.

### Running Tests

```bash
# Backend tests (from project root)
cd backend
pytest

# Frontend tests (from project root)
cd frontend
npm run test
```

---

## API Quick Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/puzzles` | List all 30 puzzles |
| GET | `/api/puzzles/{id}` | Get a single puzzle by ID |
| POST | `/api/solver/validate` | Validate a grid string |
| POST | `/api/solver/solve` | Solve with standard or mrv algorithm |
| POST | `/api/solver/visualize` | Solve and return step-by-step replay data |
| POST | `/api/benchmark/run` | Start a benchmark job (returns job ID, HTTP 202) |
| GET | `/api/benchmark/{job_id}` | Poll job status |
| GET | `/api/benchmark/{job_id}/results` | Retrieve completed job results |
| GET | `/api/analysis/summary` | Aggregated stats across all completed jobs |
| GET | `/api/analysis/comparison` | Side-by-side algorithm comparison by difficulty |
| POST | `/api/export/csv` | Download all benchmark results as CSV |

---

## Benchmark Results

> **Note:** This section will be populated after running `POST /api/benchmark/run` on all 30 puzzles.
>
> To generate results:
> 1. Start the backend: `uvicorn app.main:app --reload` from `backend/`
> 2. Send a benchmark request for each puzzle ID 1–30:
>    ```bash
>    curl -X POST http://localhost:8000/api/benchmark/run \
>         -H "Content-Type: application/json" \
>         -d '{"puzzle_id": <ID>, "repetitions": 5}'
>    ```
> 3. Poll each returned `job_id` until status is `completed`
> 4. Retrieve aggregate results from `GET /api/benchmark/{job_id}/results`
> 5. Or export everything at once via `POST /api/export/csv`

### Easy Puzzles (IDs 1–10) — Placeholder

| Metric | Standard Median | MRV Median | Improvement |
|--------|----------------|-----------|-------------|
| recursive_calls | _TBD_ | _TBD_ | _TBD_ |
| candidate_placements | _TBD_ | _TBD_ | _TBD_ |
| backtracks | _TBD_ | _TBD_ | _TBD_ |
| dead_ends | _TBD_ | _TBD_ | _TBD_ |
| candidate_checks | _TBD_ | _TBD_ | _TBD_ |
| max_recursion_depth | _TBD_ | _TBD_ | _TBD_ |
| execution_time (s) | _TBD_ | _TBD_ | _TBD_ |

### Medium Puzzles (IDs 11–20) — Placeholder

| Metric | Standard Median | MRV Median | Improvement |
|--------|----------------|-----------|-------------|
| recursive_calls | _TBD_ | _TBD_ | _TBD_ |
| candidate_placements | _TBD_ | _TBD_ | _TBD_ |
| backtracks | _TBD_ | _TBD_ | _TBD_ |
| dead_ends | _TBD_ | _TBD_ | _TBD_ |
| candidate_checks | _TBD_ | _TBD_ | _TBD_ |
| max_recursion_depth | _TBD_ | _TBD_ | _TBD_ |
| execution_time (s) | _TBD_ | _TBD_ | _TBD_ |

### Hard Puzzles (IDs 21–30) — Placeholder

| Metric | Standard Median | MRV Median | Improvement |
|--------|----------------|-----------|-------------|
| recursive_calls | _TBD_ | _TBD_ | _TBD_ |
| candidate_placements | _TBD_ | _TBD_ | _TBD_ |
| backtracks | _TBD_ | _TBD_ | _TBD_ |
| dead_ends | _TBD_ | _TBD_ | _TBD_ |
| candidate_checks | _TBD_ | _TBD_ | _TBD_ |
| max_recursion_depth | _TBD_ | _TBD_ | _TBD_ |
| execution_time (s) | _TBD_ | _TBD_ | _TBD_ |

---

## Requirements Traceability

_Requirements: 11.1, 11.2, 11.3_
