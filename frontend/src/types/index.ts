export interface Puzzle {
  id: number;
  difficulty: 'easy' | 'medium' | 'hard';
  grid: string;
}

export type StepType =
  | 'SELECT_CELL'
  | 'CHECK_CANDIDATE'
  | 'TRY'
  | 'PLACE'
  | 'BACKTRACK'
  | 'DEAD_END'
  | 'SOLVED';

export interface SolveStep {
  step_type: StepType;
  row: number;
  col: number;
  digit: number;
  previous_value: number;
  explanation: string;
  candidate_count?: number;
}

export interface Metrics {
  recursive_calls: number;
  candidate_placements: number;
  backtracks: number;
  dead_ends: number;
  candidate_checks: number;
  max_recursion_depth: number;
  execution_time: number;
}

export interface BenchmarkJob {
  job_id: string;
  status: 'pending' | 'running' | 'completed';
}

export interface AggregateStats {
  algorithm: string;
  difficulty: string;
  metric_name: string;
  median: number;
  average: number;
  minimum: number;
  maximum: number;
}

export interface ValidateResponse {
  valid: boolean;
  solution_count: number;
  detail: string;
}

export interface SolveResponse {
  solved: boolean;
  grid: string | null;
  metrics: Metrics;
}

export interface VisualizeResponse {
  steps: SolveStep[];
  metrics: Metrics;
}

export interface BenchmarkResultsResponse {
  job_id: string;
  puzzle_id: number;
  aggregates: AggregateStats[];
}
