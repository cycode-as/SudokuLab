# Design Document — SudokuLab

## Overview

SudokuLab is a monorepo application split into a Python 3.12 FastAPI backend and a React 18 TypeScript frontend. The backend owns all solver logic and data; the frontend is a pure consumer of REST API endpoints. The two top-level concerns are:

1. **Algorithm execution and measurement** — both solvers run entirely in Python and emit structured step records and metric snapshots.
2. **Async benchmark orchestration** — benchmark jobs run in background threads so the API server stays responsive; results are stored in memory (or a lightweight persistent store) and retrieved by polling.

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                    React Frontend                    │
│  Dashboard | Solver | Perf Analysis | Reports        │
│  React Router · Tailwind CSS · Recharts · Axios      │
└─────────────┬───────────────────────────────────────┘
              │  HTTP/JSON  (Axios)
┌─────────────▼───────────────────────────────────────┐
│               FastAPI Backend  (Python 3.12)         │
│                                                      │
│  ┌──────────┐  ┌──────────┐  ┌───────────────────┐  │
│  │  Puzzle  │  │  Solver  │  │  Benchmark Worker │  │
│  │  Router  │  │  Router  │  │  (ThreadPoolExec) │  │
│  └──────────┘  └──────────┘  └───────────────────┘  │
│  ┌──────────┐  ┌──────────┐  ┌───────────────────┐  │
│  │ Analysis │  │  Export  │  │   Job Registry    │  │
│  │  Router  │  │  Router  │  │   (in-memory)     │  │
│  └──────────┘  └──────────┘  └───────────────────┘  │
│                                                      │
│  ┌─────────────────────────────────────────────────┐ │
│  │          Puzzle Dataset (puzzles.json)          │ │
│  └─────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────┘
```

**Directory layout**

```
DAA_Project/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app, startup validation
│   │   ├── config.py                # Settings (CORS, dataset path)
│   │   ├── data/
│   │   │   └── puzzles.json         # 30 verified puzzles
│   │   ├── models/
│   │   │   ├── puzzle.py            # Pydantic models: Puzzle, SolveStep, Metrics
│   │   │   ├── benchmark.py         # BenchmarkJob, AggregateStats
│   │   │   └── requests.py          # Request/response schemas
│   │   ├── solvers/
│   │   │   ├── base.py              # SolverBase, shared helpers
│   │   │   ├── standard.py          # StandardBacktrackingSolver
│   │   │   └── mrv.py               # MRVBacktrackingSolver
│   │   ├── routers/
│   │   │   ├── puzzles.py           # GET /api/puzzles, GET /api/puzzles/{id}
│   │   │   ├── solver.py            # POST /api/solver/validate|solve|visualize
│   │   │   ├── benchmark.py         # POST /api/benchmark/run, GET status/results
│   │   │   ├── analysis.py          # GET /api/analysis/summary|comparison
│   │   │   └── export.py            # POST /api/export/csv
│   │   ├── services/
│   │   │   ├── puzzle_service.py    # Dataset loading and startup verification
│   │   │   ├── benchmark_service.py # Job creation, worker dispatch, registry
│   │   │   └── analysis_service.py  # Cross-job aggregation logic
│   │   └── workers/
│   │       └── benchmark_worker.py  # Background thread function
│   ├── tests/
│   │   ├── test_solvers.py
│   │   ├── test_puzzles.py
│   │   ├── test_solver_api.py
│   │   ├── test_benchmark_api.py
│   │   ├── test_analysis_api.py
│   │   └── test_export_api.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx                  # React Router setup
│   │   ├── api/
│   │   │   └── client.ts            # Axios instance + typed API calls
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── SudokuSolver.tsx
│   │   │   ├── PerformanceAnalysis.tsx
│   │   │   └── ResultsReports.tsx
│   │   ├── components/
│   │   │   ├── SudokuGrid.tsx       # 9×9 editable/display grid
│   │   │   ├── VisualizationPlayer.tsx
│   │   │   ├── MetricsTable.tsx
│   │   │   ├── AlgorithmCharts.tsx  # Recharts wrappers
│   │   │   ├── NavBar.tsx
│   │   │   └── BenchmarkResultsTable.tsx
│   │   ├── hooks/
│   │   │   ├── useVisualization.ts  # Playback state machine
│   │   │   └── useBenchmarkPoller.ts
│   │   └── types/
│   │       └── index.ts             # Shared TypeScript interfaces
│   ├── tests/
│   │   ├── pages/
│   │   └── components/
│   └── vite.config.ts
└── README.md
```

---

## Data Models

### Backend (Pydantic)

```python
# puzzle.py

class Difficulty(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"

class Puzzle(BaseModel):
    id: int
    difficulty: Difficulty
    grid: str           # 81-character string, '0' = empty

class SolveStepType(str, Enum):
    TRY       = "TRY"
    PLACE     = "PLACE"
    BACKTRACK = "BACKTRACK"
    DEAD_END  = "DEAD_END"
    SOLVED    = "SOLVED"

class SolveStep(BaseModel):
    step_type: SolveStepType
    row: int            # 0–8
    col: int            # 0–8
    digit: int          # 1–9, or 0 for BACKTRACK/DEAD_END/SOLVED

class Metrics(BaseModel):
    recursive_calls:      int
    candidate_placements: int
    backtracks:           int
    dead_ends:            int
    candidate_checks:     int
    max_recursion_depth:  int
    execution_time:       float   # seconds, via time.perf_counter()
```

```python
# benchmark.py

class JobStatus(str, Enum):
    pending   = "pending"
    running   = "running"
    completed = "completed"

class RepetitionResult(BaseModel):
    repetition: int
    algorithm:  str
    metrics:    Metrics

class AggregateStats(BaseModel):
    algorithm:  str
    difficulty: Difficulty
    metric_name: str
    median:  float
    average: float
    minimum: float
    maximum: float

class BenchmarkJob(BaseModel):
    job_id:      str
    puzzle_id:   int
    repetitions: int
    status:      JobStatus
    created_at:  datetime
    results:     list[RepetitionResult] = []
    aggregates:  list[AggregateStats]  = []
```

### Frontend (TypeScript)

```typescript
// types/index.ts

export interface Puzzle {
  id: number;
  difficulty: 'easy' | 'medium' | 'hard';
  grid: string;
}

export type StepType = 'TRY' | 'PLACE' | 'BACKTRACK' | 'DEAD_END' | 'SOLVED';

export interface SolveStep {
  step_type: StepType;
  row: number;
  col: number;
  digit: number;
}

export interface Metrics {
  recursive_calls:      number;
  candidate_placements: number;
  backtracks:           number;
  dead_ends:            number;
  candidate_checks:     number;
  max_recursion_depth:  number;
  execution_time:       number;
}

export interface BenchmarkJob {
  job_id: string;
  status: 'pending' | 'running' | 'completed';
}

export interface AggregateStats {
  algorithm:   string;
  difficulty:  string;
  metric_name: string;
  median:  number;
  average: number;
  minimum: number;
  maximum: number;
}
```

---

## Component Design

### 1. Solver Base (`solvers/base.py`)

Both solvers inherit from `SolverBase` which provides:
- `_grid`: `list[list[int]]` — mutable 9×9 working copy.
- `_metrics`: `Metrics` counter, initialised to zero.
- `_steps`: `list[SolveStep]` — populated only when `record_steps=True`.
- `_depth`: current recursion depth tracker.
- `_start`: `float` timestamp from `time.perf_counter()`.
- `_get_candidates(row, col)` — returns set of legal digits for a cell, incrementing `candidate_checks` per digit tested.
- `solve(grid: str, record_steps: bool) -> tuple[str | None, Metrics, list[SolveStep]]` — public entry point.

### 2. Standard Backtracking (`solvers/standard.py`)

```python
def _backtrack(self, record_steps: bool) -> bool:
    """Select next empty cell in row-major order."""
    cell = self._next_empty_row_major()   # O(81) scan, left→right, top→bottom
    if cell is None:
        # board full → solved
        if record_steps:
            self._emit(SolveStepType.SOLVED, 0, 0, 0)
        return True
    row, col = cell
    self._metrics.recursive_calls += 1
    self._depth += 1
    self._metrics.max_recursion_depth = max(
        self._metrics.max_recursion_depth, self._depth
    )
    for digit in range(1, 10):
        self._metrics.candidate_checks += 1
        if self._is_valid(row, col, digit):
            self._grid[row][col] = digit
            self._metrics.candidate_placements += 1
            if record_steps:
                self._emit(SolveStepType.TRY, row, col, digit)
                self._emit(SolveStepType.PLACE, row, col, digit)
            if self._backtrack(record_steps):
                return True
            # backtrack
            self._grid[row][col] = 0
            self._metrics.backtracks += 1
            if record_steps:
                self._emit(SolveStepType.BACKTRACK, row, col, digit)
    # no digit worked
    self._metrics.dead_ends += 1
    self._depth -= 1
    if record_steps:
        self._emit(SolveStepType.DEAD_END, row, col, 0)
    return False
```

### 3. MRV Backtracking (`solvers/mrv.py`)

Identical structure to Standard except cell selection:

```python
def _select_mrv_cell(self) -> tuple[int, int] | None:
    """Return empty cell with fewest legal candidates; tie-break by row-major."""
    best_cell = None
    best_count = 10  # more than max possible candidates (9)
    for r in range(9):
        for c in range(9):
            if self._grid[r][c] == 0:
                count = len(self._get_candidates(r, c))
                if count < best_count:
                    best_count = count
                    best_cell = (r, c)
    return best_cell
```

> Note: `_get_candidates` calls during MRV cell selection also increment `candidate_checks`, accurately reflecting the additional look-ahead cost of the heuristic.

### 4. Puzzle Service (`services/puzzle_service.py`)

- Loads `puzzles.json` at application startup.
- Validates schema: 30 entries, fields present, grid length 81, all digits.
- Verifies unique solutions: for each puzzle, runs a lightweight solver that stops after finding the second solution (counts 0, 1, or 2). Raises `RuntimeError` if any puzzle has 0 or 2+ solutions.
- Exposes `get_all() -> list[Puzzle]` and `get_by_id(id: int) -> Puzzle | None`.

### 5. Benchmark Service (`services/benchmark_service.py`)

```python
_jobs: dict[str, BenchmarkJob] = {}   # in-process registry
_executor = ThreadPoolExecutor(max_workers=4)

def create_job(puzzle_id: int, repetitions: int) -> str:
    job_id = str(uuid4())
    job = BenchmarkJob(job_id=job_id, puzzle_id=puzzle_id,
                       repetitions=repetitions, status=JobStatus.pending)
    _jobs[job_id] = job
    _executor.submit(_run_job, job_id)
    return job_id
```

The worker (`_run_job`) sets status to `running`, iterates `repetitions` times for each algorithm, appends `RepetitionResult` objects, then computes aggregates with `statistics.median`, `statistics.mean`, `min`, `max` over the per-metric lists, sets status to `completed`.

### 6. Analysis Service (`services/analysis_service.py`)

Reads all completed jobs from the registry, joins puzzle difficulty from the puzzle service, and groups `AggregateStats` by `(difficulty, algorithm, metric_name)` for the summary and comparison endpoints.

### 7. API Routers

| Router | Endpoints |
|--------|-----------|
| `puzzles.py` | `GET /api/puzzles`, `GET /api/puzzles/{id}` |
| `solver.py` | `POST /api/solver/validate`, `POST /api/solver/solve`, `POST /api/solver/visualize` |
| `benchmark.py` | `POST /api/benchmark/run`, `GET /api/benchmark/{job_id}`, `GET /api/benchmark/{job_id}/results` |
| `analysis.py` | `GET /api/analysis/summary`, `GET /api/analysis/comparison` |
| `export.py` | `POST /api/export/csv` |

### 8. Frontend Components

#### `SudokuGrid.tsx`
- Renders an 81-cell `<input>` grid (9 rows × 9 cols).
- Props: `initialGrid?: string`, `steps?: SolveStep[]`, `currentStepIndex?: number`, `readOnly?: boolean`, `onChange?: (grid: string) => void`.
- Highlights cells by step type: TRY (yellow), PLACE (green), BACKTRACK (red), DEAD_END (orange).
- Accepts digit 1–9; treats blank or `0` as empty; ignores other keystrokes.

#### `VisualizationPlayer.tsx`
- Manages playback of a `SolveStep[]` array.
- Uses `useVisualization` hook (see below).
- Renders: current step index / total, play/pause button, step-forward button, speed slider (1–20, integer steps).

#### `useVisualization` hook
```typescript
type PlaybackState = 'idle' | 'playing' | 'paused' | 'finished';

interface UseVisualizationReturn {
  currentIndex: number;
  state: PlaybackState;
  speed: number;        // 1–20
  play: () => void;
  pause: () => void;
  stepForward: () => void;
  setSpeed: (s: number) => void;
  reset: () => void;
}
```
Internally uses `useRef<NodeJS.Timeout>` for the interval timer. Speed maps to interval delay as `Math.round(1000 / speed)` ms (1× = 1000 ms, 20× = 50 ms).

#### `useBenchmarkPoller` hook
- Polls `GET /api/benchmark/{job_id}` every 1 s until status is `completed`, then fetches results.
- Returns `{ status, results, error }`.

#### `AlgorithmCharts.tsx`
- Receives aggregated comparison data.
- Renders a grouped `BarChart` per metric (7 charts) using Recharts, with two bars per difficulty group (standard vs. MRV).
- Accepts `metric` prop to show one chart at a time or renders all 7 in a scrollable panel.

#### `NavBar.tsx`
- Persistent top navigation using React Router `<NavLink>`.
- Four links: Dashboard (`/`), Sudoku Solver (`/solver`), Performance Analysis (`/analysis`), Results & Reports (`/reports`).

---

## API Contracts

### POST /api/solver/validate

**Request**
```json
{ "grid": "530070000600195000..." }
```
**Success 200**
```json
{ "valid": true, "solution_count": 1 }
```
**Error 422**
```json
{ "detail": "grid must be an 81-character string containing only digits 0–9" }
```

### POST /api/solver/solve

**Request**
```json
{ "grid": "...", "algorithm": "mrv" }
```
**Success 200 (solved)**
```json
{
  "solved": true,
  "grid": "534678912...",
  "metrics": {
    "recursive_calls": 142,
    "candidate_placements": 198,
    "backtracks": 56,
    "dead_ends": 24,
    "candidate_checks": 1340,
    "max_recursion_depth": 48,
    "execution_time": 0.000312
  }
}
```
**Success 200 (unsolvable)**
```json
{ "solved": false, "grid": null, "metrics": { ... } }
```

### POST /api/solver/visualize

**Success 200**
```json
{
  "steps": [
    { "step_type": "TRY",   "row": 0, "col": 2, "digit": 3 },
    { "step_type": "PLACE", "row": 0, "col": 2, "digit": 3 },
    ...
    { "step_type": "SOLVED", "row": 0, "col": 0, "digit": 0 }
  ],
  "metrics": { ... }
}
```

### POST /api/benchmark/run

**Request**
```json
{ "puzzle_id": 7, "repetitions": 5 }
```
**Response 202**
```json
{ "job_id": "a3f2c1d0-..." }
```

### GET /api/benchmark/{job_id}

**200**
```json
{ "job_id": "a3f2c1d0-...", "status": "running" }
```

### GET /api/benchmark/{job_id}/results

**200 (completed)**
```json
{
  "job_id": "...",
  "puzzle_id": 7,
  "aggregates": [
    {
      "algorithm": "standard",
      "difficulty": "medium",
      "metric_name": "recursive_calls",
      "median": 1240.0,
      "average": 1252.4,
      "minimum": 1198.0,
      "maximum": 1310.0
    },
    ...
  ]
}
```
**409 (not completed)**
```json
{ "detail": "Job a3f2c1d0-... is still in progress" }
```

### GET /api/analysis/summary

**200**
```json
{
  "summary": [
    { "algorithm": "mrv", "difficulty": "hard", "metric_name": "backtracks",
      "median": 42.0, "average": 44.1, "minimum": 30.0, "maximum": 60.0 },
    ...
  ]
}
```

### GET /api/analysis/comparison

**200**
```json
{
  "comparison": [
    {
      "difficulty": "hard",
      "metric_name": "recursive_calls",
      "standard": { "median": 15400.0, "average": 15820.0, "minimum": 14000.0, "maximum": 17200.0 },
      "mrv":      { "median": 1240.0,  "average": 1252.4,  "minimum": 1198.0,  "maximum": 1310.0 }
    },
    ...
  ]
}
```

### POST /api/export/csv

**Response 200**
```
Content-Type: text/csv
Content-Disposition: attachment; filename="sudokulab_results.csv"

puzzle_id,difficulty,algorithm,repetition,recursive_calls,candidate_placements,backtracks,dead_ends,candidate_checks,max_recursion_depth,execution_time
1,easy,standard,1,320,410,88,22,2890,32,0.000198
...
```

---

## Error Handling

| Scenario | HTTP status | Response body |
|---|---|---|
| Puzzle not found | 404 | `{ "detail": "Puzzle {id} not found" }` |
| Grid format invalid | 422 | `{ "detail": "<constraint description>" }` |
| Unknown job ID | 404 | `{ "detail": "Job {id} not found" }` |
| Job not yet complete | 409 | `{ "detail": "Job {id} is still in progress" }` |
| No completed benchmarks (analysis) | 200 | `{ "summary": [] }` / `{ "comparison": [] }` |
| No completed benchmarks (export) | 200 | CSV header row only |
| Startup puzzle integrity failure | Server won't start | `RuntimeError` logged to stderr |

FastAPI's default exception handler is extended with a custom `HTTPException` handler that always returns `{ "detail": "..." }` JSON, never HTML.

---

## Concurrency Model

The benchmark worker uses `concurrent.futures.ThreadPoolExecutor` with `max_workers=4`. Because the GIL serialises Python bytecode execution, threads are suitable here (the solve operations are CPU-bound but short-lived per repetition, and the GIL releases around I/O). For production scale, `ProcessPoolExecutor` would be preferred; for a DAA course project, threads are sufficient and avoid inter-process serialisation complexity.

The `_jobs` dictionary is accessed by both API threads (read) and worker threads (write). Writes happen only during job creation (API thread) and job execution (worker thread, one writer per job_id). Python's GIL makes individual dict reads/writes atomic, so no explicit locking is required for this access pattern. If `max_workers` is increased significantly, a `threading.Lock` guard should be added around multi-step status transitions.

---

## Puzzle Dataset Structure

```json
[
  {
    "id": 1,
    "difficulty": "easy",
    "grid": "530070000600195000098000060800060003400803001700020006060000280000419005000080079"
  },
  ...
]
```

30 entries: IDs 1–10 easy, 11–20 medium, 21–30 hard. All puzzles verified to have exactly one solution by the startup check.

---

## Frontend Routing

```tsx
// App.tsx
<Routes>
  <Route path="/"         element={<Dashboard />} />
  <Route path="/solver"   element={<SudokuSolver />} />
  <Route path="/analysis" element={<PerformanceAnalysis />} />
  <Route path="/reports"  element={<ResultsReports />} />
</Routes>
```

Vite dev proxy forwards `/api/*` to `http://localhost:8000` to avoid CORS during development.

---

## Testing Strategy

### Backend (Pytest)

- **`test_solvers.py`** — parametrised over all 30 puzzles × 2 algorithms: assert returned grid is a valid complete Sudoku, assert both algorithms return identical solutions, assert all 7 metrics are present and non-negative.
- **`test_puzzles.py`** — dataset loading, schema validation, startup unique-solution verification.
- **`test_solver_api.py`** — POST /api/solver/validate (valid, invalid, conflict, no-solution, multi-solution), POST /api/solver/solve (success, unsolvable, bad algorithm), POST /api/solver/visualize (step ordering, SOLVED last).
- **`test_benchmark_api.py`** — job creation, status polling, results retrieval (completed, 409, 404).
- **`test_analysis_api.py`** — summary/comparison with and without completed jobs.
- **`test_export_api.py`** — CSV structure, header-only when no data.

### Frontend (Vitest + React Testing Library)

- **Page tests** — render each page, assert key elements visible, mock Axios responses.
- **`SudokuGrid.test.tsx`** — digit entry accepted (1–9), blank/zero treated as empty, invalid keys ignored.
- **`VisualizationPlayer.test.tsx`** — play/pause/step update `currentIndex`, speed slider value reflected in interval delay, final step stops playback.
- **`AlgorithmCharts.test.tsx`** — Recharts BarChart rendered with correct data props.
- **`useBenchmarkPoller.test.ts`** — polling stops when status is `completed`.

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Puzzle Schema Validity

For any puzzle object loaded from the dataset, the object shall have an integer `id` unique among all puzzles, a `difficulty` value in {"easy", "medium", "hard"}, and a `grid` that is exactly 81 characters long containing only the digits 0–9.

**Validates: Requirements 1.2**

---

### Property 2: Grid Format Validation — Reject Invalid Inputs

For any string submitted to the validation endpoint, if the string's length is not 81 or it contains any character outside the range '0'–'9', the validation response shall indicate failure (HTTP 422).

**Validates: Requirements 2.1**

---

### Property 3: Conflict Detection in Validation

For any 81-character digit string in which any digit 1–9 appears more than once in the same row, column, or 3×3 box, the validation endpoint shall return `valid: false` and a description identifying the violated constraint.

**Validates: Requirements 2.2**

---

### Property 4: Solution Count Range

For any valid, conflict-free 81-character digit grid submitted for validation, the response shall include `valid: true` and `solution_count` with a value in {0, 1, 2}.

**Validates: Requirements 2.3**

---

### Property 5: Solver Correctness — Valid Solution for Any Dataset Puzzle

For any puzzle in the 30-puzzle dataset, solving with either "standard" or "mrv" shall return a grid where every row, every column, and every 3×3 box contains each of the digits 1–9 exactly once, and every pre-filled cell in the original puzzle retains its original digit.

**Validates: Requirements 3.1, 3.2, 3.3**

---

### Property 6: Both Algorithms Produce Identical Solutions

For any puzzle in the dataset, the solved grid returned by Standard Backtracking shall equal the solved grid returned by MRV Backtracking.

**Validates: Requirements 3.1, 10.3**

---

### Property 7: All Seven Metrics Present in Every Solve Response

For any puzzle solved by either algorithm via POST /api/solver/solve or POST /api/solver/visualize, the response shall include all seven metric fields (recursive_calls, candidate_placements, backtracks, dead_ends, candidate_checks, max_recursion_depth, execution_time), each with a non-negative numeric value.

**Validates: Requirements 3.4, 3.5**

---

### Property 8: Solve Step Sequence Integrity

For any solve executed via POST /api/solver/visualize on a solvable puzzle, the returned steps list shall be non-empty, every step's step_type shall be one of {TRY, PLACE, BACKTRACK, DEAD_END, SOLVED}, and the final step shall have step_type SOLVED.

**Validates: Requirements 4.1, 4.2, 4.3, 4.4, 4.5, 4.6**

---

### Property 9: Per-Repetition Metrics Completeness

For any completed benchmark job, every individual repetition record for both algorithms shall contain all seven metric fields with non-negative numeric values.

**Validates: Requirements 5.4**

---

### Property 10: Aggregate Statistics Mathematical Correctness

For any list of numeric metric values from repetitions of a benchmark, the computed aggregate statistics shall satisfy: minimum ≤ median ≤ maximum, minimum ≤ average ≤ maximum, and the minimum and maximum shall be the actual smallest and largest values in the list.

**Validates: Requirements 5.5**

---

### Property 11: CSV Row Completeness

For any set of completed benchmark results, the exported CSV shall contain exactly one data row per (algorithm, repetition, puzzle) triple, and each row shall include all required columns: puzzle_id, difficulty, algorithm, repetition, and all seven metric names.

**Validates: Requirements 7.2**

---

### Property 12: Grid Cell Input Acceptance

For any digit value in the range 1–9 entered into a cell of the SudokuGrid component, the cell's value shall be set to that digit. For any blank input or the character '0', the cell shall be treated as empty (value 0).

**Validates: Requirements 9.1**
