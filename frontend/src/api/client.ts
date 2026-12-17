import axios from 'axios';
import type {
  Puzzle,
  ValidateResponse,
  SolveResponse,
  VisualizeResponse,
  BenchmarkJob,
  BenchmarkResultsResponse,
  AggregateStats,
} from '../types';

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
});

export function fetchPuzzles(): Promise<Puzzle[]> {
  return apiClient.get<Puzzle[]>('/puzzles').then((r) => r.data);
}

export function fetchPuzzle(id: number): Promise<Puzzle> {
  return apiClient.get<Puzzle>(`/puzzles/${id}`).then((r) => r.data);
}

export function validateGrid(grid: string): Promise<ValidateResponse> {
  return apiClient.post<ValidateResponse>('/solver/validate', { grid }).then((r) => r.data);
}

export function solveGrid(grid: string, algorithm: string): Promise<SolveResponse> {
  return apiClient.post<SolveResponse>('/solver/solve', { grid, algorithm }).then((r) => r.data);
}

export function checkCell(grid: string, row: number, col: number, digit: number): Promise<{ correct: boolean }> {
  return apiClient.post<{ correct: boolean }>('/solver/check', { grid, row, col, digit }).then((r) => r.data);
}

export function getHint(grid: string, row: number, col: number): Promise<{ digit: number }> {
  return apiClient.post<{ digit: number }>('/solver/hint', { grid, row, col }).then((r) => r.data);
}

export function visualizeGrid(grid: string, algorithm: string, detailLevel: 'key' | 'full' = 'key'): Promise<VisualizeResponse> {
  return apiClient
    .post<VisualizeResponse>('/solver/visualize', { grid, algorithm, detail_level: detailLevel })
    .then((r) => r.data);
}

export function runBenchmark(
  puzzleId: number,
  repetitions?: number,
): Promise<{ job_id: string }> {
  return apiClient
    .post<{ job_id: string }>('/benchmark/run', { puzzle_id: puzzleId, repetitions })
    .then((r) => r.data);
}

export function getBenchmarkStatus(jobId: string): Promise<BenchmarkJob> {
  return apiClient.get<BenchmarkJob>(`/benchmark/${jobId}`).then((r) => r.data);
}

export function getBenchmarkResults(jobId: string): Promise<BenchmarkResultsResponse> {
  return apiClient
    .get<BenchmarkResultsResponse>(`/benchmark/${jobId}/results`)
    .then((r) => r.data);
}

export function getAnalysisSummary(): Promise<{ summary: AggregateStats[] }> {
  return apiClient
    .get<{ summary: AggregateStats[] }>('/analysis/summary')
    .then((r) => r.data);
}

export function getAnalysisComparison(): Promise<{ comparison: any[] }> {
  return apiClient
    .get<{ comparison: any[] }>('/analysis/comparison')
    .then((r) => r.data);
}

export function exportCsv(): Promise<Blob> {
  return apiClient
    .post('/export/csv', {}, { responseType: 'blob' })
    .then((r) => r.data as Blob);
}
