# Implementation Plan: SudokuLab

## Overview

Build SudokuLab as a Python 3.12 FastAPI backend + React 18 TypeScript frontend monorepo. The plan follows nine phases: backend foundation → API routers → benchmarking engine → analysis/export → React scaffold → visualization replay → performance/reports pages → testing → documentation. Each phase builds directly on the previous one; no step leaves orphaned code.

---

## Tasks

- [ ] 1. Phase 1 — Backend Foundation
  - [ ] 1.1 Scaffold backend project structure and install dependencies
    - Create `backend/` directory tree: `app/`, `app/data/`, `app/models/`, `app/solvers/`, `app/routers/`, `app/services/`, `app/workers/`, `tests/`
    - Create `backend/requirements.txt` with: `fastapi`, `uvicorn[standard]`, `pydantic`, `pytest`, `httpx`, `pytest-asyncio`
    - Create `backend/app/config.py` with CORS origins and dataset path settings
    - Create `backend/app/main.py` with the FastAPI app object, CORS middleware, and an empty startup event hook
    - _Requirements: 1.1, 8.8_

  - [ ] 1.2 Create the 30-puzzle JSON dataset
    - Create `backend/app/data/puzzles.json` with exactly 30 valid Sudoku puzzles: IDs 1–10 easy, 11–20 medium, 21–30 hard
    - Each entry must have `id`, `difficulty`, and `grid` (81-character digit string, '0' for empty)
    - _Requirements: 1.1, 1.2_

  - [ ] 1.3 Implement Pydantic data models
    - Create `backend/app/models/puzzle.py`: `Difficulty` enum, `Puzzle`, `SolveStepType` enum, `SolveStep`, `Metrics`
    - Create `backend/app/models/benchmark.py`: `JobStatus` enum, `RepetitionResult`, `AggregateStats`, `BenchmarkJob`
    - Create `backend/app/models/requests.py`: request/response schemas for all endpoints (ValidateRequest, SolveRequest, BenchmarkRunRequest, etc.)
    - _Requirements: 1.2, 3.4, 5.5_

  - [ ] 1.4 Implement the Puzzle Service with startup validation
    - Create `backend/app/services/puzzle_service.py`
    - Load `puzzles.json`, validate schema (30 entries, field presence, grid length 81, digits only)
    - Implement unique-solution verification: for each puzzle run a lightweight solver that stops after finding the second solution; raise `RuntimeError` if any puzzle has 0 or 2+ solutions
    - Expose `get_all() -> list[Puzzle]` and `get_by_id(id: int) -> Puzzle | None`
    - Wire startup verification into `main.py` startup event
    - _Requirements: 1.3, 1.4, 1.5, 1.6_

  - [ ]* 1.5 Write property test for Puzzle Schema Validity (Property 1)
    - **Property 1: Puzzle Schema Validity**
    - For every puzzle loaded from the dataset, assert: `id` is a unique integer, `difficulty` ∈ {"easy","medium","hard"}, `grid` is exactly 81 characters of digits 0–9
    - **Validates: Requirements 1.2**

  - [ ] 1.6 Implement SolverBase with shared helpers
    - Create `backend/app/solvers/base.py`
    - Define `SolverBase` with `_grid`, `_metrics`, `_steps`, `_depth`, `_start` fields
    - Implement `_get_candidates(row, col)` incrementing `candidate_checks` per digit tested
    - Implement `_is_valid(row, col, digit)` checking row, column, and 3×3 box
    - Implement `_emit(step_type, row, col, digit)` appending to `_steps`
    - Define public `solve(grid: str, record_steps: bool) -> tuple[str | None, Metrics, list[SolveStep]]` entry point
    - _Requirements: 3.4_

  - [ ] 1.7 Implement Standard Backtracking Solver
    - Create `backend/app/solvers/standard.py` extending `SolverBase`
    - Implement `_next_empty_row_major()` scanning cells left→right, top→bottom
    - Implement `_backtrack(record_steps)` as described in design: increment all metrics counters, emit TRY/PLACE/BACKTRACK/DEAD_END/SOLVED steps
    - _Requirements: 3.1, 3.2, 3.4, 3.5, 4.2, 4.3, 4.4, 4.5, 4.6_

  - [ ] 1.8 Implement MRV Backtracking Solver
    - Create `backend/app/solvers/mrv.py` extending `SolverBase`
    - Implement `_select_mrv_cell()` returning the empty cell with the fewest legal candidates, breaking ties by row-major position
    - Reuse `_backtrack` structure identical to Standard except using `_select_mrv_cell` for cell selection
    - MRV candidate-check calls during cell selection also increment `candidate_checks`
    - _Requirements: 3.1, 3.3, 3.4, 3.5, 4.2, 4.3, 4.4, 4.5, 4.6_

  - [ ]* 1.9 Write property tests for Solver Correctness (Properties 5, 6, 7, 8)
    - **Property 5: Solver Correctness — Valid Solution for Any Dataset Puzzle** — parametrize over all 30 puzzles × 2 algorithms; assert returned grid has each digit 1–9 exactly once per row/column/box and all pre-filled cells unchanged
    - **Property 6: Both Algorithms Produce Identical Solutions** — for every puzzle assert `standard_solution == mrv_solution`
    - **Property 7: All Seven Metrics Present** — assert all 7 metric fields are present and ≥ 0 in every solve response
    - **Property 8: Solve Step Sequence Integrity** — assert steps list is non-empty, all step_types valid, final step is SOLVED
    - **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 10.3**

  - [ ] 1.10 Checkpoint — Ensure all backend foundation tests pass
    - Run `pytest backend/tests/test_solvers.py backend/tests/test_puzzles.py`
    - Ensure all tests pass, ask the user if questions arise.

- [ ] 2. Phase 2 — FastAPI Routers and API Endpoints
  - [ ] 2.1 Implement Puzzles Router
    - Create `backend/app/routers/puzzles.py`
    - `GET /api/puzzles` → return all 30 puzzles via `puzzle_service.get_all()`
    - `GET /api/puzzles/{id}` → return single puzzle or HTTP 404 `{"detail": "Puzzle {id} not found"}`
    - Register router on `main.py` with prefix `/api`
    - _Requirements: 1.4, 1.5, 1.6_

  - [ ] 2.2 Implement Solver Router
    - Create `backend/app/routers/solver.py`
    - `POST /api/solver/validate`: validate 81-char digit string (HTTP 422 on malformed), check row/col/box uniqueness, run limited solver to count solutions (0/1/2), return `{valid, solution_count}`
    - `POST /api/solver/solve`: dispatch to Standard or MRV solver, return `{solved, grid, metrics}`; return `{solved: false, ...}` for unsolvable
    - `POST /api/solver/visualize`: dispatch solver with `record_steps=True`, return `{steps, metrics}`
    - Add custom HTTPException handler to `main.py` returning JSON `{"detail":"..."}` always
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 3.1, 3.5, 3.6, 3.7, 4.1, 4.7_

  - [ ]* 2.3 Write property tests for Grid Validation (Properties 2, 3, 4)
    - **Property 2: Grid Format Validation — Reject Invalid Inputs** — for strings with length ≠ 81 or non-digit characters assert HTTP 422
    - **Property 3: Conflict Detection** — for grids with any duplicate digit in row/column/box assert `valid: false`
    - **Property 4: Solution Count Range** — for valid conflict-free grids assert `solution_count` ∈ {0, 1, 2}
    - **Validates: Requirements 2.1, 2.2, 2.3, 2.4**

  - [ ]* 2.4 Write API endpoint tests for puzzles and solver routers
    - In `tests/test_puzzles.py`: test dataset loading, schema validation, startup verification
    - In `tests/test_solver_api.py`: POST validate (valid/invalid/conflict/no-solution/multi-solution), POST solve (success/unsolvable/bad-algorithm), POST visualize (step ordering, SOLVED last)
    - _Requirements: 10.1, 10.2_

  - [ ] 2.5 Checkpoint — Ensure all Phase 1 + 2 tests pass
    - Ensure all tests pass, ask the user if questions arise.

- [ ] 3. Phase 3 — Benchmarking Engine
  - [ ] 3.1 Implement Benchmark Worker
    - Create `backend/app/workers/benchmark_worker.py`
    - Implement `_run_job(job_id)`: set status → running, iterate `repetitions` times for each algorithm, append `RepetitionResult` per run, compute aggregates using `statistics.median`, `statistics.mean`, `min`, `max`, set status → completed
    - _Requirements: 5.3, 5.4, 5.5_

  - [ ] 3.2 Implement Benchmark Service
    - Create `backend/app/services/benchmark_service.py`
    - Define `_jobs: dict[str, BenchmarkJob]` registry and `ThreadPoolExecutor(max_workers=4)`
    - Implement `create_job(puzzle_id, repetitions) -> str`: generate UUID job_id, create `BenchmarkJob`, submit `_run_job` to executor, return job_id
    - Implement `get_job(job_id) -> BenchmarkJob | None` and `get_all_completed() -> list[BenchmarkJob]`
    - _Requirements: 5.1, 5.2, 5.6_

  - [ ] 3.3 Implement Benchmark Router
    - Create `backend/app/routers/benchmark.py`
    - `POST /api/benchmark/run`: validate puzzle_id exists, default repetitions=5, call `benchmark_service.create_job`, return HTTP 202 `{job_id}`
    - `GET /api/benchmark/{job_id}`: return `{job_id, status}` or HTTP 404
    - `GET /api/benchmark/{job_id}/results`: return aggregates for completed jobs, HTTP 409 if still running, HTTP 404 if unknown
    - Register router on `main.py`
    - _Requirements: 5.1, 5.2, 5.6, 5.7, 5.8, 5.9_

  - [ ]* 3.4 Write property tests for Benchmark Metrics Completeness (Properties 9, 10)
    - **Property 9: Per-Repetition Metrics Completeness** — for every `RepetitionResult` in a completed job assert all 7 metric fields are present and ≥ 0
    - **Property 10: Aggregate Statistics Mathematical Correctness** — for any list of numeric values assert `minimum ≤ median ≤ maximum` and `minimum ≤ average ≤ maximum`
    - **Validates: Requirements 5.4, 5.5**

  - [ ]* 3.5 Write API tests for benchmark router
    - In `tests/test_benchmark_api.py`: job creation (202), status polling (pending/running/completed), results retrieval (completed/409/404)
    - _Requirements: 10.2_

  - [ ] 3.6 Checkpoint — Ensure all Phase 1–3 tests pass
    - Ensure all tests pass, ask the user if questions arise.

- [ ] 4. Phase 4 — Analysis and Export Endpoints
  - [ ] 4.1 Implement Analysis Service
    - Create `backend/app/services/analysis_service.py`
    - Implement `get_summary() -> list[AggregateStats]`: read all completed jobs from registry, join puzzle difficulty from puzzle service, return aggregates grouped by `(difficulty, algorithm, metric_name)`
    - Implement `get_comparison() -> list[dict]`: group same data side-by-side as `{difficulty, metric_name, standard: {...}, mrv: {...}}`
    - _Requirements: 6.1, 6.2, 6.3_

  - [ ] 4.2 Implement Analysis Router
    - Create `backend/app/routers/analysis.py`
    - `GET /api/analysis/summary` → call `analysis_service.get_summary()`, return `{summary: [...]}` (empty array if no data)
    - `GET /api/analysis/comparison` → call `analysis_service.get_comparison()`, return `{comparison: [...]}` (empty array if no data)
    - Register router on `main.py`
    - _Requirements: 6.1, 6.2, 6.3_

  - [ ] 4.3 Implement Export Router
    - Create `backend/app/routers/export.py`
    - `POST /api/export/csv`: gather all `RepetitionResult` records from all completed jobs, generate CSV with columns `puzzle_id,difficulty,algorithm,repetition,recursive_calls,candidate_placements,backtracks,dead_ends,candidate_checks,max_recursion_depth,execution_time`
    - Return `StreamingResponse` with `Content-Type: text/csv` and `Content-Disposition: attachment; filename="sudokulab_results.csv"`
    - Return header-only CSV when no completed jobs exist
    - Register router on `main.py`
    - _Requirements: 7.1, 7.2, 7.3_

  - [ ]* 4.4 Write property test for CSV Row Completeness (Property 11)
    - **Property 11: CSV Row Completeness** — for a set of completed benchmark results assert exactly one data row per (algorithm, repetition, puzzle) triple and all required columns present
    - **Validates: Requirements 7.2**

  - [ ]* 4.5 Write API tests for analysis and export routers
    - In `tests/test_analysis_api.py`: summary and comparison with/without completed jobs
    - In `tests/test_export_api.py`: CSV structure, header-only when no data
    - _Requirements: 10.2_

  - [ ] 4.6 Checkpoint — Full backend passes all tests
    - Ensure all tests pass, ask the user if questions arise.

- [ ] 5. Phase 5 — React Frontend Scaffold and Solver Page
  - [ ] 5.1 Scaffold React frontend project
    - Create `frontend/` using Vite + React 18 + TypeScript template
    - Install dependencies: `react-router-dom`, `axios`, `tailwindcss`, `recharts`, `vitest`, `@testing-library/react`, `@testing-library/user-event`, `@vitejs/plugin-react`
    - Configure Tailwind CSS (init config, add directives to `src/index.css`)
    - Configure Vite dev proxy: forward `/api/*` to `http://localhost:8000`
    - _Requirements: 8.6, 8.7, 8.8_

  - [ ] 5.2 Create TypeScript type definitions and Axios API client
    - Create `frontend/src/types/index.ts` with all TypeScript interfaces: `Puzzle`, `SolveStep`, `StepType`, `Metrics`, `BenchmarkJob`, `AggregateStats`
    - Create `frontend/src/api/client.ts` with Axios instance (baseURL `/api`) and typed functions for every backend endpoint
    - _Requirements: 8.8_

  - [ ] 5.3 Implement NavBar and App routing
    - Create `frontend/src/components/NavBar.tsx`: persistent top nav with `<NavLink>` for Dashboard (`/`), Sudoku Solver (`/solver`), Performance Analysis (`/analysis`), Results & Reports (`/reports`)
    - Create `frontend/src/App.tsx` with `<Routes>` for all four pages, wrapping with `NavBar`
    - Create stub page components `Dashboard.tsx`, `SudokuSolver.tsx`, `PerformanceAnalysis.tsx`, `ResultsReports.tsx` with placeholder content
    - _Requirements: 8.1, 8.6_

  - [ ] 5.4 Implement SudokuGrid component
    - Create `frontend/src/components/SudokuGrid.tsx`
    - Render 81 `<input>` cells in a 9×9 grid with 3×3 sub-box borders using Tailwind
    - Props: `initialGrid?`, `steps?`, `currentStepIndex?`, `readOnly?`, `onChange?`
    - Accept digits 1–9; treat blank or '0' as empty (value 0); ignore other keystrokes
    - Highlight cells by step type: TRY (yellow), PLACE (green), BACKTRACK (red), DEAD_END (orange)
    - _Requirements: 8.3, 9.1_

  - [ ]* 5.5 Write property test for Grid Cell Input Acceptance (Property 12)
    - **Property 12: Grid Cell Input Acceptance** — for digits 1–9 assert cell value equals that digit; for blank/'0' assert cell value is 0 (empty)
    - **Validates: Requirements 9.1**

  - [ ] 5.6 Implement SudokuSolver page (solve flow)
    - Build out `frontend/src/pages/SudokuSolver.tsx`
    - Render `SudokuGrid` with manual entry enabled
    - Add dropdown to select algorithm (standard/mrv), "Validate" button, "Solve" button
    - On Validate: call `POST /api/solver/validate`; display inline error on 422 or invalid; display warning for 0/multi-solution puzzles; block Solve call if invalid
    - On Solve: call `POST /api/solver/solve`, display solution in grid and `MetricsTable`
    - Create `frontend/src/components/MetricsTable.tsx` displaying all 7 metrics with labels and values
    - _Requirements: 8.3, 9.2, 9.3, 9.4_

  - [ ] 5.7 Checkpoint — Frontend scaffold and solver page render without errors
    - Ensure all tests pass, ask the user if questions arise.

- [ ] 6. Phase 6 — Visualization Replay
  - [ ] 6.1 Implement useVisualization hook
    - Create `frontend/src/hooks/useVisualization.ts`
    - State: `currentIndex`, `state: PlaybackState` ('idle'|'playing'|'paused'|'finished'), `speed` (1–20)
    - Use `useRef<NodeJS.Timeout>` for interval timer; map speed → delay as `Math.round(1000 / speed)` ms
    - Expose: `play()`, `pause()`, `stepForward()`, `setSpeed(s)`, `reset()`
    - Auto-stop and transition to 'finished' when `currentIndex` reaches last step
    - _Requirements: 4.8, 4.9, 4.10_

  - [ ] 6.2 Implement VisualizationPlayer component and wire into SudokuSolver page
    - Create `frontend/src/components/VisualizationPlayer.tsx`
    - Uses `useVisualization` hook
    - Renders: step counter (currentIndex / total), Play/Pause button, Step Forward button, speed slider (1–20 integer steps)
    - Add "Visualize" button to `SudokuSolver.tsx`; on click call `POST /api/solver/visualize`, pass steps to `VisualizationPlayer` and `SudokuGrid`
    - `SudokuGrid` reads `steps[currentStepIndex]` to highlight the active cell
    - On reaching final SOLVED step, display solved state and stop playback
    - _Requirements: 4.8, 4.9, 4.10_

  - [ ]* 6.3 Write Vitest tests for VisualizationPlayer and useVisualization
    - In `frontend/tests/components/VisualizationPlayer.test.tsx`: assert play/pause/step update `currentIndex`, speed slider value reflected in interval delay, final step stops playback automatically
    - _Requirements: 10.4, 10.5_

  - [ ] 6.4 Checkpoint — Visualization replay plays, pauses, and steps correctly
    - Ensure all tests pass, ask the user if questions arise.

- [ ] 7. Phase 7 — Performance Analysis and Reports Pages
  - [ ] 7.1 Implement useBenchmarkPoller hook
    - Create `frontend/src/hooks/useBenchmarkPoller.ts`
    - Poll `GET /api/benchmark/{job_id}` every 1 s until status is `completed`
    - On completion, fetch `GET /api/benchmark/{job_id}/results`
    - Return `{ status, results, error }`
    - Clear interval on unmount to avoid memory leaks
    - _Requirements: 5.6, 5.7_

  - [ ] 7.2 Implement AlgorithmCharts component
    - Create `frontend/src/components/AlgorithmCharts.tsx`
    - Receives aggregated comparison data as props
    - Renders a grouped `BarChart` per metric (7 charts) using Recharts, two bars per difficulty group (standard vs. MRV)
    - Accepts `metric` prop to show a single chart or renders all 7 in a scrollable panel
    - Add tooltips and axis labels
    - _Requirements: 8.4_

  - [ ] 7.3 Implement Performance Analysis page
    - Build out `frontend/src/pages/PerformanceAnalysis.tsx`
    - Fetch `GET /api/analysis/comparison` on page load
    - Render `AlgorithmCharts` with comparison data for all 7 metrics
    - Show loading and empty-state messages appropriately
    - _Requirements: 8.4_

  - [ ] 7.4 Implement BenchmarkResultsTable component and Results & Reports page
    - Create `frontend/src/components/BenchmarkResultsTable.tsx`: tabular display of `AggregateStats` with columns for algorithm, difficulty, metric, median, average, min, max
    - Build out `frontend/src/pages/ResultsReports.tsx`
    - Fetch `GET /api/analysis/summary` on page load, render `BenchmarkResultsTable`
    - Add "Export CSV" button: call `POST /api/export/csv` and trigger browser file download
    - _Requirements: 8.5, 7.1_

  - [ ] 7.5 Implement Dashboard page
    - Build out `frontend/src/pages/Dashboard.tsx`
    - Fetch `GET /api/analysis/summary` on load; display key summary stats (total benchmarks, algorithm comparison highlights)
    - Render navigation cards/links to Solver, Analysis, and Reports pages
    - _Requirements: 8.2_

  - [ ]* 7.6 Write Vitest page and component tests
    - In `frontend/tests/pages/`: render each page, assert key elements visible, mock Axios responses for each page
    - In `frontend/tests/components/`: `SudokuGrid.test.tsx` (digit acceptance), `AlgorithmCharts.test.tsx` (Recharts BarChart rendered with correct data), `useBenchmarkPoller.test.ts` (polling stops on completed)
    - _Requirements: 10.4_

  - [ ] 7.7 Checkpoint — All frontend pages render and display data from mocked API
    - Ensure all tests pass, ask the user if questions arise.

- [ ] 8. Phase 8 — Full Test Suite
  - [ ] 8.1 Complete backend Pytest suite
    - Ensure all test files exist and are complete: `test_solvers.py`, `test_puzzles.py`, `test_solver_api.py`, `test_benchmark_api.py`, `test_analysis_api.py`, `test_export_api.py`
    - `test_solvers.py`: parametrize over all 30 puzzles × 2 algorithms (60 cases); assert valid solution, identical results between algorithms, all 7 metrics present and ≥ 0
    - Verify zero failures across the full Pytest suite
    - _Requirements: 10.1, 10.2, 10.3, 10.6_

  - [ ] 8.2 Complete frontend Vitest suite
    - Ensure all test files exist and are complete under `frontend/tests/`
    - Add any missing tests for pages, components, and hooks identified in Phases 5–7
    - Verify zero failures across the full Vitest suite
    - _Requirements: 10.4, 10.5, 10.7_

  - [ ] 8.3 Checkpoint — Zero failures in both test suites
    - Run `pytest backend/` and `vitest --run` in `frontend/`
    - Ensure all tests pass, ask the user if questions arise.

- [ ] 9. Phase 9 — Documentation
  - [ ] 9.1 Write README.md
    - Create `README.md` in the project root with sections:
      - Project overview and research objective
      - Algorithm descriptions for Standard and MRV Backtracking with pseudocode for both
      - Time and space complexity analysis: Standard O(9^n) worst case; explanation of how MRV reduces effective branching factor in practice
      - Benchmark methodology: dataset description, repetition count, metric definitions, aggregate statistics method
      - Instructions for running backend locally (`uvicorn app.main:app --reload` from `backend/`) and frontend locally (`npm run dev` from `frontend/`)
      - Real benchmark results placeholder section (to be populated after running `POST /api/benchmark/run` on all 30 puzzles)
    - _Requirements: 11.1, 11.2, 11.3_

---

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP
- Each task references specific requirements for traceability
- Checkpoints validate incremental correctness before proceeding to the next phase
- Property tests validate universal correctness guarantees from the design document
- Unit/API tests validate specific examples and boundary conditions
- The backend must be running before frontend integration tests or manual testing
- Real benchmark results for README section 11.3 require executing the full benchmark suite after implementation

---

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.2"] },
    { "id": 1, "tasks": ["1.3"] },
    { "id": 2, "tasks": ["1.4", "1.6"] },
    { "id": 3, "tasks": ["1.5", "1.7"] },
    { "id": 4, "tasks": ["1.8", "2.1"] },
    { "id": 5, "tasks": ["1.9", "2.2"] },
    { "id": 6, "tasks": ["2.3", "2.4", "3.1"] },
    { "id": 7, "tasks": ["3.2"] },
    { "id": 8, "tasks": ["3.3"] },
    { "id": 9, "tasks": ["3.4", "3.5", "4.1"] },
    { "id": 10, "tasks": ["4.2", "4.3"] },
    { "id": 11, "tasks": ["4.4", "4.5"] },
    { "id": 12, "tasks": ["5.1"] },
    { "id": 13, "tasks": ["5.2"] },
    { "id": 14, "tasks": ["5.3", "5.4"] },
    { "id": 15, "tasks": ["5.5", "5.6"] },
    { "id": 16, "tasks": ["6.1"] },
    { "id": 17, "tasks": ["6.2"] },
    { "id": 18, "tasks": ["6.3", "7.1", "7.2"] },
    { "id": 19, "tasks": ["7.3", "7.4"] },
    { "id": 20, "tasks": ["7.5"] },
    { "id": 21, "tasks": ["7.6"] },
    { "id": 22, "tasks": ["8.1", "8.2"] },
    { "id": 23, "tasks": ["9.1"] }
  ]
}
```
