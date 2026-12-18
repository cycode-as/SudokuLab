import { useState, useEffect, useRef } from 'react';
import SudokuGrid from '../components/SudokuGrid';
import VisualizationPlayer from '../components/VisualizationPlayer';
import { fetchPuzzles, validateGrid, solveGrid, visualizeGrid } from '../api/client';
import { useVisualization } from '../hooks/useVisualization';
import type { Puzzle, ValidateResponse, SolveResponse, SolveStep, Metrics } from '../types';
import type { StepType } from '../types';

type Algorithm = 'standard' | 'mrv';
type Mode = 'predefined' | 'custom';

// ── Step log helpers ──────────────────────────────────────────────────────────

const STEP_ICON: Record<StepType, string> = {
  SELECT_CELL:     '🔵',
  CHECK_CANDIDATE: '🟡',
  TRY:             '🟡',
  PLACE:           '🟢',
  BACKTRACK:       '🔴',
  DEAD_END:        '🟠',
  SOLVED:          '✅',
};

const STEP_LABEL: Record<StepType, string> = {
  SELECT_CELL:     'Select Cell',
  CHECK_CANDIDATE: 'Check Candidate',
  TRY:             'Try',
  PLACE:           'Place',
  BACKTRACK:       'Backtrack',
  DEAD_END:        'Dead End',
  SOLVED:          'Solved',
};

const STEP_BG: Record<StepType, string> = {
  SELECT_CELL:     'rgba(78,205,196,0.12)',
  CHECK_CANDIDATE: 'rgba(245,184,0,0.12)',
  TRY:             'rgba(245,184,0,0.18)',
  PLACE:           'rgba(134,239,172,0.25)',
  BACKTRACK:       'rgba(232,80,58,0.12)',
  DEAD_END:        'rgba(253,186,116,0.25)',
  SOLVED:          'rgba(78,205,196,0.20)',
};

const STEP_ACTIVE_BG: Record<StepType, string> = {
  SELECT_CELL:     'rgba(78,205,196,0.30)',
  CHECK_CANDIDATE: 'rgba(245,184,0,0.35)',
  TRY:             'rgba(245,184,0,0.40)',
  PLACE:           'rgba(134,239,172,0.55)',
  BACKTRACK:       'rgba(232,80,58,0.28)',
  DEAD_END:        'rgba(253,186,116,0.50)',
  SOLVED:          'rgba(78,205,196,0.40)',
};

function stepShortDesc(step: SolveStep): string {
  const cell = `R${step.row + 1}C${step.col + 1}`;
  switch (step.step_type) {
    case 'SELECT_CELL':     return `${cell} selected`;
    case 'CHECK_CANDIDATE': return `${cell} — check ${step.digit}`;
    case 'TRY':             return `${cell} — try ${step.digit}`;
    case 'PLACE':           return `${cell} ← ${step.digit}`;
    case 'BACKTRACK':       return `${cell} — remove ${step.digit}`;
    case 'DEAD_END':        return `${cell} dead end`;
    case 'SOLVED':          return 'Puzzle solved!';
    default:                return '';
  }
}

// ── StepLog component (virtualized — only renders ~40 rows around current) ───

const WINDOW_SIZE = 20; // rows above and below current index to render

interface StepLogProps {
  steps: SolveStep[];
  currentIndex: number;
  onJump: (index: number) => void;
}

function StepLog({ steps, currentIndex, onJump }: StepLogProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const activeRef    = useRef<HTMLButtonElement>(null);

  // Auto-scroll active entry into view
  useEffect(() => {
    activeRef.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }, [currentIndex]);

  if (!steps.length) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center px-4" style={{ color: '#9ca3af' }}>
        <span className="text-3xl mb-2">📋</span>
        <p className="text-sm">Run Visualize to see the step log.</p>
      </div>
    );
  }

  // Compute virtual window
  const start = Math.max(0, currentIndex - WINDOW_SIZE);
  const end   = Math.min(steps.length - 1, currentIndex + WINDOW_SIZE);
  const paddingTop    = start * 44; // approx 44px per row
  const paddingBottom = (steps.length - 1 - end) * 44;

  return (
    <div ref={containerRef} className="overflow-y-auto h-full pr-1">
      {/* Spacer above virtual window */}
      {paddingTop > 0 && <div style={{ height: paddingTop }} />}

      {steps.slice(start, end + 1).map((step, offset) => {
        const i = start + offset;
        const isActive = i === currentIndex;
        const bg = isActive
          ? STEP_ACTIVE_BG[step.step_type]
          : i < currentIndex ? STEP_BG[step.step_type] : 'transparent';
        const opacity = i > currentIndex ? 0.45 : 1;

        return (
          <button
            key={i}
            ref={isActive ? activeRef : null}
            onClick={() => onJump(i)}
            className="w-full text-left px-3 py-2 rounded-xl mb-0.5 transition-all"
            style={{
              backgroundColor: bg,
              opacity,
              border: isActive ? '1.5px solid rgba(26,26,46,0.15)' : '1.5px solid transparent',
            }}
          >
            <div className="flex items-start gap-2">
              <span className="text-xs font-mono shrink-0 mt-0.5" style={{ color: '#9ca3af', minWidth: '2.4rem' }}>
                #{i + 1}
              </span>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-1.5">
                  <span className="text-xs">{STEP_ICON[step.step_type]}</span>
                  <span className="text-xs font-bold uppercase tracking-wide"
                    style={{ color: isActive ? '#1A1A2E' : '#6B7280' }}>
                    {STEP_LABEL[step.step_type]}
                  </span>
                </div>
                <p className="text-xs mt-0.5 truncate" style={{ color: isActive ? '#1A1A2E' : '#9ca3af' }}>
                  {stepShortDesc(step)}
                </p>
              </div>
            </div>
          </button>
        );
      })}

      {/* Spacer below virtual window */}
      {paddingBottom > 0 && <div style={{ height: paddingBottom }} />}
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────────

export default function SudokuSolver() {
  const [puzzles, setPuzzles]               = useState<Puzzle[]>([]);
  const [puzzlesLoading, setPuzzlesLoading] = useState(true);
  const [puzzlesError, setPuzzlesError]     = useState<string | null>(null);
  const [mode, setMode]                     = useState<Mode>('predefined');
  const [difficultyFilter, setDifficultyFilter] = useState<'easy' | 'medium' | 'hard'>('easy');
  const [selectedPuzzleId, setSelectedPuzzleId] = useState<number | null>(null);
  const [grid, setGrid]                     = useState<string>('0'.repeat(81));
  const [originalGrid, setOriginalGrid]     = useState<string>('0'.repeat(81));
  const [algorithm, setAlgorithm]           = useState<Algorithm>('standard');
  const [validationResult, setValidationResult] = useState<ValidateResponse | null>(null);
  const [solveResult, setSolveResult]       = useState<SolveResponse | null>(null);
  const [isValidating, setIsValidating]     = useState(false);
  const [isSolving, setIsSolving]           = useState(false);
  const [isFetchingViz, setIsFetchingViz]   = useState(false);
  const [vizSteps, setVizSteps]             = useState<SolveStep[]>([]);
  const [vizMetrics, setVizMetrics]         = useState<Metrics | null>(null);
  const [showViz, setShowViz]               = useState(false);
  const [error, setError]                   = useState<string | null>(null);
  const [detailLevel, setDetailLevel]       = useState<'key' | 'full'>('key');

  const vizState = useVisualization(vizSteps, originalGrid);

  useEffect(() => { loadPuzzleList(); }, []);

  function loadPuzzleList() {
    setPuzzlesLoading(true); setPuzzlesError(null);
    fetchPuzzles()
      .then((data) => {
        setPuzzles(data);
        const first = data.find((p) => p.difficulty === 'easy');
        if (first) setSelectedPuzzleId(first.id);
      })
      .catch((err: unknown) => setPuzzlesError(err instanceof Error ? err.message : 'Failed to load puzzles.'))
      .finally(() => setPuzzlesLoading(false));
  }

  const filteredPuzzles = puzzles.filter((p) => p.difficulty === difficultyFilter);

  function loadPuzzle() {
    const p = puzzles.find((p) => p.id === selectedPuzzleId);
    if (!p) return;
    setGrid(p.grid); setOriginalGrid(p.grid); resetSolverState();
  }

  function loadRandom() {
    if (!filteredPuzzles.length) return;
    const p = filteredPuzzles[Math.floor(Math.random() * filteredPuzzles.length)];
    setSelectedPuzzleId(p.id); setGrid(p.grid); setOriginalGrid(p.grid); resetSolverState();
  }

  function resetSolverState() {
    setValidationResult(null); setSolveResult(null);
    setVizSteps([]); setVizMetrics(null); setShowViz(false); setError(null);
    vizState.restart();
  }

  function handleReset()     { setGrid(originalGrid); resetSolverState(); }
  function handleClearGrid() { setGrid('0'.repeat(81)); setOriginalGrid('0'.repeat(81)); resetSolverState(); }

  function handleSwitchMode(m: Mode) {
    setMode(m);
    if (m === 'custom') { setOriginalGrid('0'.repeat(81)); resetSolverState(); }
  }

  async function handleValidate() {
    setError(null); setValidationResult(null); setSolveResult(null); setIsValidating(true);
    try { setValidationResult(await validateGrid(grid)); }
    catch (err) { setError(err instanceof Error ? err.message : 'Validation failed.'); }
    finally { setIsValidating(false); }
  }

  async function handleSolve() {
    if (!validationResult?.valid) return;
    setError(null); setSolveResult(null); setShowViz(false); setIsSolving(true);
    try { setSolveResult(await solveGrid(grid, algorithm)); }
    catch (err) { setError(err instanceof Error ? err.message : 'Solve failed.'); }
    finally { setIsSolving(false); }
  }

  async function handleVisualize() {
    if (!validationResult?.valid) return;
    setError(null); setVizSteps([]); setVizMetrics(null); setShowViz(false);
    vizState.restart(); setIsFetchingViz(true);
    try {
      const r = await visualizeGrid(grid, algorithm, detailLevel);
      setVizSteps(r.steps); setVizMetrics(r.metrics); setShowViz(true);
    } catch (err) { setError(err instanceof Error ? err.message : 'Visualization failed.'); }
    finally { setIsFetchingViz(false); }
  }

  // Jump to a specific step index (from step log click)
  function handleJumpToStep(index: number) {
    vizState.jumpTo(index);
  }

  let validationWarning: string | null = null;
  if (validationResult) {
    if (!validationResult.valid)                    validationWarning = validationResult.detail || 'Invalid puzzle.';
    else if (validationResult.solution_count === 0) validationWarning = 'No solution exists for this puzzle.';
    else if (validationResult.solution_count > 1)   validationWarning = 'Multiple solutions exist for this puzzle.';
  }

  const canSolve    = validationResult?.valid === true;
  const isVizActive = showViz && vizSteps.length > 0;
  const isVizSolved = isVizActive && vizState.playbackState === 'finished';
  const displayGrid    = solveResult?.solved && solveResult.grid ? solveResult.grid : grid;
  const displayInitial = solveResult?.solved && solveResult.grid ? solveResult.grid : originalGrid;

  return (
    <div className="space-y-5">

      {/* ══ HEADER ══════════════════════════════════════════════════════════ */}
      <div className="card !p-4 flex items-center justify-between gap-4" style={{ backgroundColor: '#F5B800' }}>
        <div>
          <h1 className="text-xl font-extrabold" style={{ color: '#1A1A2E' }}>Sudoku Solver</h1>
          <p className="text-sm mt-0.5" style={{ color: 'rgba(26,26,46,0.65)' }}>
            Load a puzzle, validate, solve, or watch the algorithm step by step.
          </p>
        </div>
        <span className="text-4xl hidden sm:block select-none">🧩</span>
      </div>

      {/* ══ SECTION A — CONFIGURATION (compact top bar) ═════════════════════ */}
      <div className="card !p-4 space-y-3">
        {/* Row 1: mode + difficulty + puzzle + load/random */}
        <div className="flex flex-wrap items-end gap-3">
          {/* Mode */}
          <div className="flex gap-1">
            {(['predefined', 'custom'] as Mode[]).map((m) => (
              <button key={m} onClick={() => handleSwitchMode(m)}
                className="px-3 py-1.5 rounded-xl text-xs font-bold transition-all"
                style={mode === m
                  ? { backgroundColor: '#F5B800', color: '#1A1A2E' }
                  : { backgroundColor: '#f3f4f6', color: '#6B7280' }}>
                {m === 'predefined' ? '📚 Dataset' : '✏️ Custom'}
              </button>
            ))}
          </div>

          {mode === 'predefined' && !puzzlesLoading && !puzzlesError && (
            <>
              {/* Difficulty */}
              <div>
                <label htmlFor="difficulty-filter" className="block text-xs font-bold mb-1" style={{ color: '#6B7280' }}>
                  Difficulty
                </label>
                <select id="difficulty-filter" value={difficultyFilter}
                  onChange={(e) => {
                    const d = e.target.value as 'easy' | 'medium' | 'hard';
                    setDifficultyFilter(d);
                    const f = puzzles.find((p) => p.difficulty === d);
                    if (f) setSelectedPuzzleId(f.id);
                  }}
                  className="border border-gray-200 rounded-xl px-3 py-1.5 text-sm bg-white outline-none">
                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                </select>
              </div>

              {/* Puzzle */}
              <div>
                <label className="block text-xs font-bold mb-1" style={{ color: '#6B7280' }}>Puzzle</label>
                <select value={selectedPuzzleId ?? ''}
                  onChange={(e) => setSelectedPuzzleId(Number(e.target.value))}
                  className="border border-gray-200 rounded-xl px-3 py-1.5 text-sm bg-white outline-none">
                  {filteredPuzzles.map((p) => (
                    <option key={p.id} value={p.id}>Puzzle #{p.id}</option>
                  ))}
                </select>
              </div>

              <button onClick={loadPuzzle} disabled={selectedPuzzleId === null} className="btn-primary !px-4 !py-1.5 !text-xs">
                Load Puzzle
              </button>
              <button onClick={loadRandom} className="btn-ghost !px-4 !py-1.5 !text-xs">Random</button>
            </>
          )}

          {mode === 'predefined' && puzzlesLoading && (
            <span className="text-xs" style={{ color: '#6B7280' }}>Loading puzzles…</span>
          )}
          {mode === 'predefined' && puzzlesError && (
            <span className="text-xs" style={{ color: '#E8503A' }}>
              {puzzlesError} <button onClick={loadPuzzleList} className="underline">Retry</button>
            </span>
          )}
        </div>

        {/* Row 2: algorithm + actions */}
        <div className="flex flex-wrap items-center gap-2">
          {/* Algorithm */}
          <select id="algorithm" value={algorithm} onChange={(e) => setAlgorithm(e.target.value as Algorithm)}
            className="border border-gray-200 rounded-xl px-3 py-1.5 text-sm font-semibold bg-white outline-none">
            <option value="standard">Standard Backtracking</option>
            <option value="mrv">MRV Backtracking</option>
          </select>

          <div className="w-px h-6 bg-gray-200" />

          <button onClick={handleValidate} disabled={isValidating} className="btn-primary !px-4 !py-1.5 !text-xs">
            {isValidating ? 'Validating…' : 'Validate'}
          </button>
          <button onClick={handleSolve} disabled={!canSolve || isSolving} className="btn-secondary !px-4 !py-1.5 !text-xs">
            {isSolving ? 'Solving…' : 'Solve'}
          </button>
          <button onClick={handleVisualize} disabled={!canSolve || isFetchingViz}
            className="px-4 py-1.5 text-xs font-bold rounded-xl text-white transition-all disabled:opacity-40 disabled:cursor-not-allowed"
            style={{ backgroundColor: '#1A1A2E' }}>
            {isFetchingViz ? 'Loading…' : '▶ Visualize'}
          </button>

          {/* Detail level toggle */}
          <div className="flex items-center gap-1 ml-1">
            <span className="text-xs" style={{ color: '#6B7280' }}>Steps:</span>
            {(['key', 'full'] as const).map((lvl) => (
              <button key={lvl} onClick={() => setDetailLevel(lvl)}
                className="px-2 py-1 text-xs rounded-lg border transition-all"
                style={detailLevel === lvl
                  ? { backgroundColor: '#1A1A2E', color: '#fff', borderColor: '#1A1A2E' }
                  : { backgroundColor: '#fff', color: '#6B7280', borderColor: '#e5e7eb' }}>
                {lvl === 'key' ? 'Key' : 'Full'}
              </button>
            ))}
          </div>

          <div className="w-px h-6 bg-gray-200" />

          <button onClick={handleReset} className="btn-ghost !px-3 !py-1.5 !text-xs">↩ Reset</button>
          <button onClick={handleClearGrid} className="btn-ghost !px-3 !py-1.5 !text-xs">🗑 Clear</button>
        </div>

        {/* Feedback row */}
        {(validationWarning || (validationResult?.valid && !validationWarning) || error || (solveResult && !solveResult.solved)) && (
          <div>
            {validationWarning && (
              <p className="text-xs font-medium px-1" style={{ color: '#D49E00' }}>⚠️ {validationWarning}</p>
            )}
            {validationResult?.valid && !validationWarning && (
              <p className="text-xs font-semibold px-1" style={{ color: '#32B5AC' }}>✓ Valid puzzle with a unique solution.</p>
            )}
            {error && (
              <p className="text-xs font-medium px-1" style={{ color: '#E8503A' }}>✗ {error}</p>
            )}
            {solveResult && !solveResult.solved && (
              <p className="text-xs font-medium px-1" style={{ color: '#D49E00' }}>⚠️ The solver could not find a solution.</p>
            )}
          </div>
        )}
      </div>

      {/* ══ SECTION B — WORKSPACE ═══════════════════════════════════════════
           Layout:  [ Board ]  [ Viz Player ]  [ Execution Log ]
           The outer row is flex. Board is auto-width. Player takes remaining
           space. Log is fixed 280px and matches the row height via flex.
      ═══════════════════════════════════════════════════════════════════════ */}
      <div style={{ display: 'flex', gap: '1.25rem', alignItems: 'flex-start' }}>

        {/* ── Col 1: Sudoku Grid (auto width, no stretch) ── */}
        <div className="card !p-4 shrink-0 flex flex-col items-center gap-3">
          {isVizActive ? (
            <SudokuGrid
              initialGrid={originalGrid}
              clueGrid={originalGrid}
              vizGrid={vizState.vizGrid}
              currentStep={vizState.currentStep}
              readOnly
            />
          ) : (
            <SudokuGrid
              key={displayInitial}
              initialGrid={displayGrid}
              clueGrid={mode === 'predefined' ? originalGrid : undefined}
              readOnly={solveResult?.solved === true}
              onChange={(g) => { setGrid(g); resetSolverState(); }}
            />
          )}
          {isVizSolved && (
            <div className="w-full rounded-xl px-3 py-2 text-xs font-semibold text-center"
              style={{ backgroundColor: 'rgba(78,205,196,0.2)', color: '#32B5AC', border: '1px solid rgba(78,205,196,0.3)' }}>
              ✅ Solved in {vizState.totalSteps} steps!
            </div>
          )}
        </div>

        {/* ── Col 2 + 3 wrapper: takes remaining width, fixed height ───────
             Give this a fixed height so the execution log can scroll inside. */}
        <div style={{ flex: 1, minWidth: 0, display: 'flex', gap: '1.25rem', height: '560px', alignItems: 'stretch' }}>

          {/* Col 2: Visualization Player + Metrics in empty space */}
          <div style={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column', gap: '1rem', overflowY: 'auto' }}>
            {isVizActive && <VisualizationPlayer vizState={vizState} />}
            {!isVizActive && !solveResult && (
              <div className="card flex flex-col items-center justify-center text-center"
                style={{ flex: 1, color: '#9ca3af' }}>
                <span className="text-4xl mb-3">🔍</span>
                <p className="text-sm font-medium">Validate a puzzle, then click Visualize to watch the algorithm.</p>
              </div>
            )}

            {/* Metrics fill the remaining space in col 2 */}
            {((isVizActive && vizMetrics) || (solveResult && !isVizActive)) && (
              <div className="card" style={{ flex: 1 }}>
                <div className="flex items-center gap-3 mb-3">
                  <span className="text-xs font-bold uppercase tracking-widest" style={{ color: '#6B7280' }}>
                    {isVizActive ? 'Algorithm Metrics' : 'Solve Metrics'}
                  </span>
                  {isVizActive && (
                    <span className="text-xs px-2 py-0.5 rounded-full font-semibold"
                      style={{ backgroundColor: 'rgba(78,205,196,0.15)', color: '#32B5AC' }}>
                      {vizState.currentIndex + 1} / {vizState.totalSteps} steps
                    </span>
                  )}
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '0.5rem' }}>
                  {[
                    { key: 'recursive_calls',      label: 'Recursive Calls', icon: '🔁' },
                    { key: 'candidate_placements', label: 'Placements',      icon: '📌' },
                    { key: 'backtracks',           label: 'Backtracks',      icon: '↩️' },
                    { key: 'dead_ends',            label: 'Dead Ends',       icon: '🚫' },
                    { key: 'candidate_checks',     label: 'Checks',          icon: '🔍' },
                    { key: 'max_recursion_depth',  label: 'Max Depth',       icon: '📏' },
                    { key: 'execution_time',       label: 'Time',            icon: '⏱️' },
                  ].map(({ key, label, icon }) => {
                    const m = (isVizActive ? vizMetrics : solveResult?.metrics) as Record<string, number> | null;
                    if (!m) return null;
                    const val = m[key];
                    const formatted = key === 'execution_time' ? `${val.toFixed(4)} s` : val.toLocaleString();
                    return (
                      <div key={key} className="rounded-xl px-3 py-2 flex items-center gap-2"
                        style={{ backgroundColor: '#f9fafb', border: '1px solid #f0f0f0' }}>
                        <span className="text-sm shrink-0">{icon}</span>
                        <div className="min-w-0">
                          <div className="font-mono font-bold text-sm truncate" style={{ color: '#1A1A2E' }}>{formatted}</div>
                          <div className="text-xs truncate" style={{ color: '#9ca3af' }}>{label}</div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>

          {/* Col 3: Execution Log — fixed width, internal scroll */}
          <div className="card !p-0 shrink-0"
            style={{ width: '280px', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
            {/* Header */}
            <div className="px-4 py-3 border-b border-gray-100 flex items-center justify-between shrink-0">
              <div>
                <h2 className="text-xs font-bold uppercase tracking-widest" style={{ color: '#1A1A2E' }}>
                  Execution Log
                </h2>
                {isVizActive && (
                  <p className="text-xs mt-0.5" style={{ color: '#9ca3af' }}>
                    {vizSteps.length} steps · click any to jump
                  </p>
                )}
              </div>
              {isVizActive && (
                <span className="text-xs font-mono font-bold px-2 py-0.5 rounded-lg"
                  style={{ backgroundColor: '#f3f4f6', color: '#1A1A2E' }}>
                  {vizState.currentIndex + 1}/{vizState.totalSteps}
                </span>
              )}
            </div>

            {/* Legend */}
            {isVizActive && (
              <div className="px-4 py-2 border-b border-gray-50 flex flex-wrap gap-2 shrink-0"
                style={{ backgroundColor: '#fafafa' }}>
                {[
                  { color: 'rgba(78,205,196,0.4)',  label: 'Select' },
                  { color: 'rgba(245,184,0,0.4)',   label: 'Check'  },
                  { color: 'rgba(134,239,172,0.6)', label: 'Place'  },
                  { color: 'rgba(232,80,58,0.3)',   label: 'Back'   },
                  { color: 'rgba(253,186,116,0.5)', label: 'Dead'   },
                ].map(({ color, label }) => (
                  <span key={label} className="flex items-center gap-1 text-xs" style={{ color: '#6B7280' }}>
                    <span className="w-2 h-2 rounded-full inline-block" style={{ backgroundColor: color }} />
                    {label}
                  </span>
                ))}
              </div>
            )}

            {/* Scrollable step list — this is the only scroll region */}
            <div style={{ flex: 1, overflowY: 'auto', padding: '0.5rem' }}>
              <StepLog
                steps={vizSteps}
                currentIndex={vizState.currentIndex}
                onJump={handleJumpToStep}
              />
            </div>
          </div>

        </div>{/* end col 2+3 wrapper */}
      </div>{/* end workspace row */}
    </div>
  );
}
