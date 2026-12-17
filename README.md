# 🔢 SudokuLab

### An Interactive Analysis of Backtracking Algorithms Using Sudoku

SudokuLab is a **Design and Analysis of Algorithms (DAA) project** that compares Standard Backtracking and MRV (Minimum Remaining Values) Backtracking for solving Sudoku puzzles.

The project investigates how the MRV heuristic affects search efficiency by measuring algorithm operations, visualizing execution steps, and benchmarking both approaches on the same dataset of 30 Sudoku puzzles.

## 🎯 Objectives

- Implement Standard and MRV Backtracking algorithms.
- Compare their search efficiency using measurable performance metrics.
- Visualize algorithm execution step by step.
- Explain cell selection, candidate checking, placement, and backtracking.
- Benchmark both algorithms across different puzzle difficulties.
- Present comparative results through charts and CSV reports.

## ✨ Features

- **Sudoku Solver:** Load dataset puzzles or enter custom puzzles.
- **Two Algorithms:** Standard Backtracking and MRV Backtracking.
- **Interactive Visualization:** Observe cell selection, candidate evaluation, number placement, and backtracking.
- **Step-by-Step Explanations:** Understand why each algorithm operation occurs.
- **Playback Controls:** Play, pause, step forward, step backward, restart, and adjust visualization speed.
- **Performance Metrics:** Track seven algorithm performance indicators.
- **Benchmarking:** Run repeated comparisons across 30 puzzles.
- **Performance Analysis:** Visualize comparative results using charts.
- **CSV Export:** Download benchmark execution data for further analysis.

## 🧠 Algorithms

### 1. Standard Backtracking

Uses recursive trial and error to solve Sudoku.

- Selects the next empty cell in row-major order.
- Tries digits from 1 to 9.
- Checks row, column, and 3×3 subgrid constraints.
- Places valid candidates.
- Backtracks when a choice leads to an unsuccessful branch.

### 2. MRV Backtracking

Uses the Minimum Remaining Values heuristic to improve cell selection.

- Evaluates the legal candidates of empty cells.
- Selects the cell with the fewest available candidates.
- Tries the available values recursively.
- Identifies constrained cells and certain dead ends earlier.

**Key Difference:** Standard Backtracking selects the next empty cell, whereas MRV selects the most constrained empty cell.

Both algorithms have an exponential worst-case search complexity, but MRV can reduce practical search effort through better variable selection.

## 📊 Performance Metrics

Both algorithms are evaluated using seven metrics:

| Metric | Description |
|---|---|
| Recursive Calls | Number of recursive function calls |
| Candidate Placements | Number of attempted value placements |
| Backtracks | Number of removed placements |
| Dead Ends | Search states with no valid candidates |
| Candidate Checks | Number of candidate validity checks |
| Maximum Recursion Depth | Deepest recursive call level |
| Execution Time | Time taken to solve the puzzle |

## 🧪 Benchmarking

The benchmarking system evaluates both algorithms using the same dataset.

| Parameter | Value |
|---|---:|
| Total Puzzles | 30 |
| Easy | 10 |
| Medium | 10 |
| Hard | 10 |
| Algorithms | 2 |
| Repetitions per puzzle per algorithm | 5 |
| Total Executions | 300 |

Results are aggregated using mean, median, minimum, and maximum values.

## 🏗️ System Architecture

```text
          React + TypeScript
                 |
              Axios
                 |
                 v
            FastAPI Backend
                 |
       +---------+---------+
       |         |         |
       v         v         v
    Standard    MRV    Visualization
   Backtracking Backtracking  Events
       |         |
       +----+----+
            |
            v
     Performance Metrics
            |
       +----+------+
       |           |
       v           v
   Benchmark    Analysis
       |           |
       +-----+-----+
             |
             v
       Charts / CSV
```

All Sudoku-solving and algorithm execution logic is handled by the backend. The frontend handles visualization, user interaction, and result presentation.

## 🛠️ Tech Stack

| Category | Technology |
|---|---|
| Backend | Python 3.12, FastAPI |
| Validation | Pydantic v2 |
| Frontend | React 18, TypeScript |
| Build Tool | Vite |
| Styling | Tailwind CSS |
| API Communication | Axios |
| Charts | Recharts |
| Background Processing | ThreadPoolExecutor |
| Backend Testing | Pytest |
| Frontend Testing | Vitest |

## 📁 Project Structure

```text
DAA_Project/
│
├── backend/
│   ├── app/
│   │   ├── data/          # Sudoku puzzle dataset
│   │   ├── models/        # Data models and schemas
│   │   ├── solvers/       # Standard and MRV algorithms
│   │   ├── routers/       # API endpoints
│   │   ├── services/      # Benchmark and analysis services
│   │   ├── workers/       # Background benchmark execution
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── api/           # API client
│   │   ├── components/    # Reusable UI components
│   │   ├── pages/         # Dashboard, Solver, Analysis, Reports
│   │   ├── hooks/         # Visualization and benchmark hooks
│   │   ├── types/
│   │   └── App.tsx
│   ├── tests/
│   └── package.json
│
└── README.md
```

## ⚙️ Installation and Setup

### Prerequisites

- Python 3.12
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/cycode-as/SudokuLab
cd DAA_Project
```

### 2. Start the Backend

```bash
cd backend
python -m venv venv
```

Activate the virtual environment:

**Windows PowerShell:**
```powershell
.\venv\Scripts\Activate.ps1
```

**Linux / macOS:**
```bash
source venv/bin/activate
```

Install dependencies and start the server:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend: http://localhost:8000

API Documentation: http://localhost:8000/docs

### 3. Start the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

## 🧪 Running Tests

**Backend:**
```bash
cd backend
pytest tests/ -v
```

**Frontend:**
```bash
cd frontend
npm run test
```

## 📡 API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/puzzles` | Retrieve puzzles |
| GET | `/api/puzzles/{id}` | Retrieve a specific puzzle |
| POST | `/api/solver/validate` | Validate a puzzle |
| POST | `/api/solver/solve` | Solve a puzzle |
| POST | `/api/solver/visualize` | Generate visualization steps |
| POST | `/api/benchmark/run` | Start benchmarking |
| GET | `/api/benchmark/{job_id}` | Check benchmark status |
| GET | `/api/benchmark/{job_id}/results` | Retrieve benchmark results |
| GET | `/api/analysis/summary` | Retrieve aggregated statistics |
| GET | `/api/analysis/comparison` | Compare algorithms |
| POST | `/api/export/csv` | Export benchmark results |

## 📚 Project Purpose

SudokuLab demonstrates how heuristic-based optimization can influence the practical performance of recursive search algorithms.

By combining algorithm implementation, interactive visualization, benchmarking, and performance analysis, it provides an educational environment for understanding backtracking and the role of heuristics in problem-solving.

---

**Project:** SudokuLab  
**Domain:** Design and Analysis of Algorithms  
**Focus:** Comparative Analysis of Standard Backtracking and MRV Backtracking
