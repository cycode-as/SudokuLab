# Requirements Document

## Introduction

SudokuLab is an academic project for a Design and Analysis of Algorithms (DAA) course. It provides an interactive platform for solving 9×9 Sudoku puzzles using two algorithmic approaches — Standard Recursive Backtracking and MRV-optimized Backtracking — and experimentally analyzes how the MRV heuristic affects search efficiency. All solving logic runs exclusively in a Python backend. A React frontend presents four pages: Dashboard, Sudoku Solver, Performance Analysis, and Results & Reports.

The research objective is to compare both algorithms across a 30-puzzle dataset (10 easy, 10 medium, 10 hard) on seven metrics: recursive calls, candidate placements, backtracks, dead ends, candidate checks, maximum recursion depth, and execution time. Benchmarks run 5 repetitions per algorithm per puzzle and report median, average, minimum, and maximum for each metric. Results must reflect genuine algorithm execution; no hardcoding or simulation is permitted.

---

## Glossary

- **Standard Backtracking**: A recursive Sudoku solver that selects cells in row-major order and backtracks on conflict.
- **MRV Backtracking**: A recursive Sudoku solver that selects the most-constrained cell (fewest legal candidates) at each step, then backtracks on conflict.
- **Metric**: One of seven measurements collected during a solve: recursive calls, candidate placements, backtracks, dead ends, candidate checks, max recursion depth, and execution time.
- **Benchmark Job**: A background task that executes both algorithms on a specified puzzle for a specified number of repetitions and stores aggregate statistics.
- **Solve Step**: A discrete solver event of type TRY, PLACE, BACKTRACK, DEAD_END, or SOLVED, recorded in order during a solve for visualization replay.
- **Puzzle**: A 9×9 grid encoded as an 81-character string of digits (0 represents an empty cell), with an associated difficulty label (easy, medium, or hard) and a unique integer ID.
- **Dataset**: The 30 verified puzzles stored as JSON in the backend, covering 10 easy, 10 medium, and 10 hard puzzles.
- **Visualization Replay**: A frontend animation that plays back recorded Solve Steps at a user-controlled speed, with play, pause, and step controls.
- **Backend**: The Python 3.12 FastAPI application that exposes all API endpoints and contains all solver logic.
- **Frontend**: The React 18 TypeScript single-page application served by Vite that consumes Backend API endpoints.
- **Solver**: The Backend component responsible for executing Standard Backtracking or MRV Backtracking and collecting metrics and Solve Steps.
- **Benchmark Worker**: The Backend background process that executes Benchmark Jobs asynchronously.
- **Job ID**: A unique string identifier returned when a Benchmark Job is created, used to poll job status and retrieve results.
- **Aggregate Statistics**: The median, average, minimum, and maximum values computed across repetitions for each Metric.

---

## Requirements

### Requirement 1 — Puzzle Dataset

**User Story:** As a researcher, I want access to 30 verified Sudoku puzzles across three difficulty levels, so that I can run reproducible benchmarks and comparisons.

#### Acceptance Criteria

1. THE Backend SHALL store exactly 30 Sudoku puzzles in a JSON file: 10 labeled easy, 10 labeled medium, and 10 labeled hard.
2. THE Backend SHALL represent each puzzle as an object with fields: `id` (unique integer), `difficulty` (one of "easy", "medium", "hard"), and `grid` (81-character string of digits where "0" denotes an empty cell).
3. THE Backend SHALL verify at startup that every stored puzzle has a unique solution, rejecting any puzzle with zero or multiple solutions by raising a configuration error.
4. WHEN a GET /api/puzzles request is received, THE Backend SHALL return the full list of 30 puzzles with their `id`, `difficulty`, and `grid` fields.
5. WHEN a GET /api/puzzles/{id} request is received with a valid `id`, THE Backend SHALL return the single puzzle matching that `id`.
6. IF a GET /api/puzzles/{id} request is received with an `id` that does not match any stored puzzle, THEN THE Backend SHALL return HTTP 404 with a JSON error message.

---

### Requirement 2 — Puzzle Validation

**User Story:** As a user, I want to validate a manually entered puzzle before solving it, so that I can confirm it is well-formed and solvable.

#### Acceptance Criteria

1. WHEN a POST /api/solver/validate request is received with a `grid` field, THE Backend SHALL verify that the grid is an 81-character string containing only the digits 0–9.
2. WHEN a POST /api/solver/validate request is received with a valid grid, THE Backend SHALL check that no digit 1–9 appears more than once in any row, column, or 3×3 box.
3. WHEN a POST /api/solver/validate request is received with a valid, conflict-free grid, THE Backend SHALL return a JSON response with `valid: true` and a `solution_count` field set to 0, 1, or 2 (where 2 indicates multiple solutions exist).
4. IF a POST /api/solver/validate request is received with a grid that violates length, character, or uniqueness constraints, THEN THE Backend SHALL return HTTP 422 with a JSON body describing which constraint failed.

---

### Requirement 3 — Puzzle Solving with Metrics

**User Story:** As a researcher, I want to solve a Sudoku puzzle with a chosen algorithm and receive collected metrics, so that I can analyze algorithm performance on individual puzzles.

#### Acceptance Criteria

1. WHEN a POST /api/solver/solve request is received with a `grid` and an `algorithm` field set to "standard" or "mrv", THE Backend SHALL solve the puzzle using the specified algorithm entirely in Python.
2. WHILE executing Standard Backtracking, THE Solver SHALL select the next empty cell in row-major order (left to right, top to bottom).
3. WHILE executing MRV Backtracking, THE Solver SHALL select the empty cell with the fewest legal candidate digits at each recursive step, breaking ties by row-major position.
4. THE Solver SHALL record all seven Metrics during each solve: recursive calls, candidate placements, backtracks, dead ends, candidate checks, max recursion depth, and execution time measured with `time.perf_counter()`.
5. WHEN a puzzle is solved successfully, THE Backend SHALL return HTTP 200 with the solved grid and all seven Metric values.
6. IF the puzzle has no solution, THEN THE Backend SHALL return HTTP 200 with `solved: false` and the seven Metric values collected up to the point of failure.
7. THE Backend SHALL execute no JavaScript for any part of the solving logic; all algorithmic computation SHALL occur in Python.

---

### Requirement 4 — Solve Step Visualization Data

**User Story:** As a user, I want to replay a step-by-step visualization of the solving process, so that I can observe how each algorithm traverses the search space.

#### Acceptance Criteria

1. WHEN a POST /api/solver/visualize request is received with a `grid` and an `algorithm` field, THE Backend SHALL execute the specified algorithm and record each Solve Step in order.
2. THE Solver SHALL emit a Solve Step of type TRY when a candidate digit is tested in a cell.
3. THE Solver SHALL emit a Solve Step of type PLACE when a digit is confirmed in a cell.
4. THE Solver SHALL emit a Solve Step of type BACKTRACK when the solver removes a digit and returns to a previous cell.
5. THE Solver SHALL emit a Solve Step of type DEAD_END when no candidate digits remain for a cell.
6. THE Solver SHALL emit a Solve Step of type SOLVED when the puzzle is complete.
7. WHEN the solve is complete, THE Backend SHALL return HTTP 200 with the ordered list of Solve Steps and all seven Metric values.
8. THE Frontend SHALL render the Sudoku grid and replay Solve Steps using play, pause, and single-step controls.
9. WHILE Visualization Replay is active, THE Frontend SHALL allow the user to adjust playback speed using a slider with discrete steps from 1× to 20×.
10. WHEN playback reaches the final Solve Step, THE Frontend SHALL display the solved grid and stop playback automatically.

---

### Requirement 5 — Benchmark Execution

**User Story:** As a researcher, I want to run benchmarks that execute both algorithms multiple times on a puzzle, so that I can obtain statistically meaningful performance comparisons.

#### Acceptance Criteria

1. WHEN a POST /api/benchmark/run request is received with a `puzzle_id` and an optional `repetitions` field, THE Backend SHALL create a Benchmark Job and return HTTP 202 with the Job ID.
2. WHERE the `repetitions` field is omitted, THE Backend SHALL default to 5 repetitions.
3. THE Benchmark Worker SHALL execute both Standard Backtracking and MRV Backtracking for the specified number of repetitions each, in a background thread or process that does not block the API server.
4. THE Benchmark Worker SHALL collect all seven Metrics for every individual repetition run.
5. THE Benchmark Worker SHALL compute Aggregate Statistics (median, average, minimum, maximum) for each Metric across repetitions, separately for each algorithm.
6. WHEN a GET /api/benchmark/{job_id} request is received, THE Backend SHALL return the current job status as one of "pending", "running", or "completed".
7. WHEN a GET /api/benchmark/{job_id}/results request is received for a completed job, THE Backend SHALL return all Aggregate Statistics for both algorithms.
8. IF a GET /api/benchmark/{job_id} or GET /api/benchmark/{job_id}/results request is received with an unknown Job ID, THEN THE Backend SHALL return HTTP 404 with a JSON error message.
9. IF a GET /api/benchmark/{job_id}/results request is received for a job that has not yet completed, THEN THE Backend SHALL return HTTP 409 with a message indicating the job is still in progress.

---

### Requirement 6 — Analysis Endpoints

**User Story:** As a researcher, I want aggregated comparison data across all completed benchmarks, so that I can analyze algorithm efficiency trends by difficulty level.

#### Acceptance Criteria

1. WHEN a GET /api/analysis/summary request is received, THE Backend SHALL return Aggregate Statistics for each algorithm aggregated across all completed Benchmark Jobs, grouped by difficulty level.
2. WHEN a GET /api/analysis/comparison request is received, THE Backend SHALL return a side-by-side comparison of all seven Metrics for Standard Backtracking versus MRV Backtracking, grouped by difficulty level.
3. IF no completed Benchmark Jobs exist, THEN THE Backend SHALL return HTTP 200 with empty arrays for the summary and comparison data rather than an error.

---

### Requirement 7 — CSV Export

**User Story:** As a researcher, I want to export benchmark results as a CSV file, so that I can process data in external tools.

#### Acceptance Criteria

1. WHEN a POST /api/export/csv request is received, THE Backend SHALL return an HTTP 200 response with `Content-Type: text/csv` and a CSV file attachment.
2. THE Backend SHALL include one row per algorithm per repetition per puzzle in the exported CSV, with columns for puzzle ID, difficulty, algorithm name, repetition number, and all seven Metric values.
3. IF no completed Benchmark Jobs exist, THEN THE Backend SHALL return an HTTP 200 response with a CSV containing only the header row.

---

### Requirement 8 — Frontend Pages

**User Story:** As a user, I want a multi-page interface, so that I can navigate between solving puzzles, viewing visualizations, analyzing performance, and reading reports.

#### Acceptance Criteria

1. THE Frontend SHALL provide four navigable pages: Dashboard, Sudoku Solver, Performance Analysis, and Results & Reports, accessible via a persistent navigation component.
2. WHEN the Dashboard page is loaded, THE Frontend SHALL display summary statistics from GET /api/analysis/summary and links to the other pages.
3. WHEN the Sudoku Solver page is loaded, THE Frontend SHALL display a 9×9 grid that accepts manual puzzle entry and provides controls to select an algorithm, solve, and visualize.
4. WHEN the Performance Analysis page is loaded, THE Frontend SHALL display charts rendered by Recharts comparing the two algorithms across all seven Metrics, grouped by difficulty.
5. WHEN the Results & Reports page is loaded, THE Frontend SHALL display tabular benchmark results and provide a button to trigger CSV export via POST /api/export/csv.
6. THE Frontend SHALL use React Router for client-side routing between pages.
7. THE Frontend SHALL use Tailwind CSS for all styling with no custom CSS files unless Tailwind utilities are insufficient.
8. THE Frontend SHALL communicate with the Backend exclusively through the defined API endpoints using Axios or the Fetch API; no solver logic SHALL exist in the Frontend.

---

### Requirement 9 — Manual Puzzle Entry

**User Story:** As a user, I want to enter a custom Sudoku puzzle on the Solver page, so that I can test algorithms on puzzles outside the dataset.

#### Acceptance Criteria

1. WHEN the user enters digits into the Sudoku grid on the Solver page, THE Frontend SHALL accept digits 1–9 and treat blank or zero input as an empty cell.
2. WHEN the user submits a manually entered puzzle, THE Frontend SHALL call POST /api/solver/validate before calling POST /api/solver/solve or POST /api/solver/visualize.
3. IF the validation response indicates the puzzle is invalid, THEN THE Frontend SHALL display an inline error message describing the validation failure and SHALL NOT call the solve or visualize endpoints.
4. IF the validation response indicates the puzzle has no solution or multiple solutions, THEN THE Frontend SHALL display a warning message and allow the user to proceed or cancel.

---

### Requirement 10 — Testing

**User Story:** As a developer, I want comprehensive automated tests, so that I can verify correctness of algorithms, API endpoints, and frontend components.

#### Acceptance Criteria

1. THE Backend test suite SHALL use Pytest and SHALL include tests for both solver algorithms verifying that every puzzle in the Dataset is solved correctly and produces a valid 9×9 solution with no conflicts.
2. THE Backend test suite SHALL include tests for every API endpoint covering success cases, expected error codes, and boundary inputs.
3. THE Backend test suite SHALL verify that MRV Backtracking and Standard Backtracking produce identical solutions for the same puzzle.
4. THE Frontend test suite SHALL use Vitest and React Testing Library and SHALL include tests for every page component covering rendering and key user interactions.
5. THE Frontend test suite SHALL include tests for the Visualization Replay component verifying that play, pause, step, and speed controls update component state correctly.
6. WHEN the full Pytest suite is executed, THE Backend SHALL report zero failures.
7. WHEN the full Vitest suite is executed, THE Frontend SHALL report zero failures.

---

### Requirement 11 — Documentation

**User Story:** As a reviewer, I want a comprehensive README, so that I can understand the project's research methodology, algorithms, and results.

#### Acceptance Criteria

1. THE project root SHALL contain a README.md with sections covering: project overview, algorithm descriptions with pseudocode for both Standard and MRV Backtracking, time and space complexity analysis, benchmark methodology, real benchmark results from running the full dataset, and instructions for running the backend and frontend locally.
2. THE README.md SHALL include a complexity analysis section that states the worst-case time complexity of Standard Backtracking as O(9^n) where n is the number of empty cells, and explains how MRV reduces the effective branching factor in practice.
3. THE README.md SHALL include real benchmark results produced by executing POST /api/benchmark/run on all 30 Dataset puzzles, not fabricated values.
