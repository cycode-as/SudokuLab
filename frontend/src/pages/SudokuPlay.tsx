import { useState, useEffect, useCallback } from 'react';
import { fetchPuzzles, checkCell, getHint } from '../api/client';
import type { Puzzle } from '../types';

// ── Types ─────────────────────────────────────────────────────────────────────

type CellState = 'clue' | 'correct' | 'incorrect' | 'hint' | 'empty';

interface MoveRecord {
  index: number;          // 0–80
  prevValue: number;      // value before this move
  nextValue: number;      // value after this move
  prevState: CellState;   // cell state before
  nextState: CellState;   // cell state after
  mistakeDelta: number;   // +1 if move added a mistake, -1 if it removed one, 0 otherwise
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function countDigit(cells: number[], digit: number): number {
  return cells.filter((v) => v === digit).length;
}

function buildNumberCounts(cells: number[]): Record<number, number> {
  const counts: Record<number, number> = {};
  for (let d = 1; d <= 9; d++) counts[d] = countDigit(cells, d);
  return counts;
}

function isComplete(cells: number[], states: CellState[]): boolean {
  for (let i = 0; i < 81; i++) {
    if (cells[i] === 0) return false;
    if (states[i] === 'incorrect') return false;
  }
  return true;
}

// ── Cell component ────────────────────────────────────────────────────────────

interface PlayCellProps {
  value: number;
  cellState: CellState;
  selected: boolean;
  highlighted: boolean;    // same digit as selected cell
  onSelect: () => void;
  row: number;
  col: number;
}

function PlayCell({ value, cellState, selected, highlighted, onSelect, row, col }: PlayCellProps) {
  const borderRight  = (col === 2 || col === 5) ? '2px solid rgba(26,26,46,0.35)' : '1px solid #e5e7eb';
  const borderBottom = (row === 2 || row === 5) ? '2px solid rgba(26,26,46,0.35)' : '1px solid #e5e7eb';

  let bg = '#ffffff';
  if (selected)              bg = '#FFF0B3';        // amber selection
  else if (highlighted)      bg = 'rgba(245,184,0,0.12)';
  else if (cellState === 'incorrect') bg = 'rgba(232,80,58,0.12)';
  else if (cellState === 'hint')      bg = 'rgba(78,205,196,0.12)';
  else if (cellState === 'clue')      bg = '#fafafa';

  let color = '#1A1A2E';
  let fontWeight = '800';
  if (cellState === 'correct')   { color = '#4ECDC4'; fontWeight = '700'; }
  if (cellState === 'hint')      { color = '#32B5AC'; fontWeight = '700'; }
  if (cellState === 'incorrect') { color = '#E8503A'; fontWeight = '700'; }
  if (cellState === 'empty')     { color = '#1A1A2E'; fontWeight = '600'; }

  return (
    <button
      onClick={onSelect}
      style={{
        width: '2.5rem',
        height: '2.5rem',
        textAlign: 'center',
        fontSize: '1rem',
        fontWeight,
        color,
        backgroundColor: bg,
        borderRight,
        borderBottom,
        borderTop: 'none',
        borderLeft: 'none',
        outline: 'none',
        cursor: cellState === 'clue' ? 'default' : 'pointer',
        transition: 'background-color 0.1s',
        lineHeight: 1,
      }}
      aria-label={`Cell row ${row + 1} col ${col + 1}${value ? ` value ${value}` : ''}`}
    >
      {value !== 0 ? String(value) : ''}
    </button>
  );
}

// ── Number keyboard ───────────────────────────────────────────────────────────

interface NumKeyboardProps {
  counts: Record<number, number>;
  onNumber: (d: number) => void;
  disabled: boolean;
}

function NumKeyboard({ counts, onNumber, disabled }: NumKeyboardProps) {
  return (
    <div className="flex gap-2 flex-wrap justify-center">
      {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((d) => {
        const remaining = 9 - (counts[d] ?? 0);
        const exhausted = remaining <= 0;
        return (
          <button
            key={d}
            onClick={() => !exhausted && !disabled && onNumber(d)}
            disabled={exhausted || disabled}
            style={{
              width: '3rem',
              height: '3.5rem',
              borderRadius: '0.75rem',
              border: '1.5px solid',
              borderColor: exhausted ? '#e5e7eb' : '#d1d5db',
              backgroundColor: exhausted ? '#f9fafb' : '#ffffff',
              color: exhausted ? '#d1d5db' : '#1A1A2E',
              fontWeight: 800,
              fontSize: '1.25rem',
              cursor: exhausted || disabled ? 'not-allowed' : 'pointer',
              opacity: disabled && !exhausted ? 0.6 : 1,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '1px',
              transition: 'all 0.1s',
            }}
            aria-label={`Enter ${d}, ${remaining} remaining`}
          >
            <span>{d}</span>
            <span style={{ fontSize: '0.6rem', fontWeight: 500, color: exhausted ? '#d1d5db' : '#9ca3af' }}>
              {remaining}
            </span>
          </button>
        );
      })}
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────────

export default function SudokuPlay() {
  // Puzzle selection
  const [puzzles, setPuzzles]                   = useState<Puzzle[]>([]);
  const [puzzlesLoading, setPuzzlesLoading]     = useState(true);
  const [puzzlesError, setPuzzlesError]         = useState<string | null>(null);
  const [difficultyFilter, setDifficultyFilter] = useState<'easy' | 'medium' | 'hard'>('easy');
  const [selectedPuzzleId, setSelectedPuzzleId] = useState<number | null>(null);

  // Game state
  const [originalGrid, setOriginalGrid]  = useState<string>('');   // puzzle clues (never changes)
  const [cells, setCells]                = useState<number[]>(new Array(81).fill(0));
  const [cellStates, setCellStates]      = useState<CellState[]>(new Array(81).fill('empty'));
  const [selectedIndex, setSelectedIndex] = useState<number | null>(null);
  const [mistakes, setMistakes]          = useState(0);
  const [moveHistory, setMoveHistory]    = useState<MoveRecord[]>([]);
  const [gameStarted, setGameStarted]    = useState(false);
  const [gameComplete, setGameComplete]  = useState(false);
  const [hintMessage, setHintMessage]    = useState<string | null>(null);
  const [errorMessage, setErrorMessage]  = useState<string | null>(null);
  const [isCheckingOrHinting, setIsCheckingOrHinting] = useState(false);

  // Load puzzles on mount
  useEffect(() => {
    setPuzzlesLoading(true);
    fetchPuzzles()
      .then((data) => {
        setPuzzles(data);
        const first = data.find((p) => p.difficulty === 'easy');
        if (first) setSelectedPuzzleId(first.id);
      })
      .catch((err: unknown) => setPuzzlesError(err instanceof Error ? err.message : 'Failed to load puzzles.'))
      .finally(() => setPuzzlesLoading(false));
  }, []);

  const filteredPuzzles = puzzles.filter((p) => p.difficulty === difficultyFilter);
  const numberCounts = buildNumberCounts(cells);

  // ── Start game ──────────────────────────────────────────────────────────────
  function startGame() {
    const puzzle = puzzles.find((p) => p.id === selectedPuzzleId);
    if (!puzzle) return;

    const initCells = puzzle.grid.split('').map(Number);
    const initStates: CellState[] = initCells.map((v) => v !== 0 ? 'clue' : 'empty');

    setOriginalGrid(puzzle.grid);
    setCells(initCells);
    setCellStates(initStates);
    setSelectedIndex(null);
    setMistakes(0);
    setMoveHistory([]);
    setGameStarted(true);
    setGameComplete(false);
    setHintMessage(null);
    setErrorMessage(null);
  }

  function resetGame() {
    if (!originalGrid) return;
    const initCells = originalGrid.split('').map(Number);
    const initStates: CellState[] = initCells.map((v) => v !== 0 ? 'clue' : 'empty');
    setCells(initCells);
    setCellStates(initStates);
    setSelectedIndex(null);
    setMistakes(0);
    setMoveHistory([]);
    setGameComplete(false);
    setHintMessage(null);
    setErrorMessage(null);
  }

  // ── Cell selection ──────────────────────────────────────────────────────────
  function selectCell(index: number) {
    if (gameComplete) return;
    setSelectedIndex(index);
    setHintMessage(null);
    setErrorMessage(null);
  }

  // ── Place a number ──────────────────────────────────────────────────────────
  const placeNumber = useCallback(async (digit: number) => {
    if (selectedIndex === null || gameComplete) return;
    if (cellStates[selectedIndex] === 'clue') return;

    // Don't allow placing if number is exhausted
    if (numberCounts[digit] >= 9) return;

    setHintMessage(null);
    setErrorMessage(null);
    setIsCheckingOrHinting(true);

    try {
      const prevValue = cells[selectedIndex];
      const prevState = cellStates[selectedIndex];

      // Check against actual solution via backend
      const result = await checkCell(originalGrid, Math.floor(selectedIndex / 9), selectedIndex % 9, digit);
      const nextState: CellState = result.correct ? 'correct' : 'incorrect';

      // Compute mistake delta
      let mistakeDelta = 0;
      if (!result.correct) mistakeDelta += 1;
      if (prevState === 'incorrect') mistakeDelta -= 1;

      const nextCells = [...cells];
      nextCells[selectedIndex] = digit;
      const nextStates = [...cellStates];
      nextStates[selectedIndex] = nextState;

      // Record move
      const move: MoveRecord = {
        index: selectedIndex,
        prevValue,
        nextValue: digit,
        prevState,
        nextState,
        mistakeDelta,
      };

      setCells(nextCells);
      setCellStates(nextStates);
      setMistakes((m) => Math.max(0, m + mistakeDelta));
      setMoveHistory((h) => [...h, move]);

      if (!result.correct) {
        setErrorMessage('Incorrect number. Try again!');
      }

      // Check completion
      if (isComplete(nextCells, nextStates)) {
        setGameComplete(true);
      }
    } finally {
      setIsCheckingOrHinting(false);
    }
  }, [selectedIndex, gameComplete, cellStates, cells, originalGrid, numberCounts]);

  // ── Erase ───────────────────────────────────────────────────────────────────
  function handleErase() {
    if (selectedIndex === null || gameComplete) return;
    if (cellStates[selectedIndex] === 'clue') return;
    if (cells[selectedIndex] === 0) return;

    setHintMessage(null);
    setErrorMessage(null);

    const prevValue = cells[selectedIndex];
    const prevState = cellStates[selectedIndex];
    const mistakeDelta = prevState === 'incorrect' ? -1 : 0;

    const nextCells = [...cells];
    nextCells[selectedIndex] = 0;
    const nextStates = [...cellStates];
    nextStates[selectedIndex] = 'empty';

    const move: MoveRecord = {
      index: selectedIndex,
      prevValue,
      nextValue: 0,
      prevState,
      nextState: 'empty',
      mistakeDelta,
    };

    setCells(nextCells);
    setCellStates(nextStates);
    setMistakes((m) => Math.max(0, m + mistakeDelta));
    setMoveHistory((h) => [...h, move]);
  }

  // ── Undo ────────────────────────────────────────────────────────────────────
  function handleUndo() {
    if (moveHistory.length === 0 || gameComplete) return;

    const last = moveHistory[moveHistory.length - 1];
    const nextCells = [...cells];
    nextCells[last.index] = last.prevValue;
    const nextStates = [...cellStates];
    nextStates[last.index] = last.prevState;

    setCells(nextCells);
    setCellStates(nextStates);
    setMistakes((m) => Math.max(0, m - last.mistakeDelta));
    setMoveHistory((h) => h.slice(0, -1));
    setSelectedIndex(last.index);
    setHintMessage(null);
    setErrorMessage(null);
  }

  // ── Hint ────────────────────────────────────────────────────────────────────
  async function handleHint() {
    if (gameComplete) return;
    setHintMessage(null);
    setErrorMessage(null);

    if (selectedIndex === null) {
      setHintMessage('Select an empty cell first to get a hint.');
      return;
    }
    if (cellStates[selectedIndex] === 'clue') {
      setHintMessage('That cell is an original clue — select an empty cell.');
      return;
    }
    if (cells[selectedIndex] !== 0) {
      setHintMessage('Erase the cell first, then request a hint for an empty cell.');
      return;
    }

    setIsCheckingOrHinting(true);
    try {
      const result = await getHint(originalGrid, Math.floor(selectedIndex / 9), selectedIndex % 9);
      const digit = result.digit;

      if (numberCounts[digit] >= 9) {
        setHintMessage(`Hint: the answer is ${digit}, but it's already placed 9 times.`);
        return;
      }

      const prevValue = cells[selectedIndex];
      const prevState = cellStates[selectedIndex];

      const nextCells = [...cells];
      nextCells[selectedIndex] = digit;
      const nextStates = [...cellStates];
      nextStates[selectedIndex] = 'hint';

      const move: MoveRecord = {
        index: selectedIndex,
        prevValue,
        nextValue: digit,
        prevState,
        nextState: 'hint',
        mistakeDelta: 0,  // hints never count as mistakes
      };

      setCells(nextCells);
      setCellStates(nextStates);
      setMoveHistory((h) => [...h, move]);
      setHintMessage(`Hint applied: ${digit} in Row ${Math.floor(selectedIndex / 9) + 1}, Col ${(selectedIndex % 9) + 1}.`);

      if (isComplete(nextCells, nextStates)) {
        setGameComplete(true);
      }
    } catch {
      setHintMessage('Could not get a hint. Make sure the puzzle is valid.');
    } finally {
      setIsCheckingOrHinting(false);
    }
  }

  // ── Physical keyboard ───────────────────────────────────────────────────────
  useEffect(() => {
    if (!gameStarted || gameComplete) return;

    function onKey(e: KeyboardEvent) {
      if (e.key >= '1' && e.key <= '9') {
        placeNumber(parseInt(e.key, 10));
      } else if (e.key === 'Backspace' || e.key === 'Delete') {
        handleErase();
      } else if ((e.ctrlKey || e.metaKey) && e.key === 'z') {
        e.preventDefault();
        handleUndo();
      }
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [gameStarted, gameComplete, placeNumber, selectedIndex, cells, cellStates, moveHistory]);

  // ── Derived ─────────────────────────────────────────────────────────────────
  const selectedValue = selectedIndex !== null ? cells[selectedIndex] : 0;
  const canUndo = moveHistory.length > 0 && !gameComplete;
  const canErase = selectedIndex !== null
    && cellStates[selectedIndex] !== 'clue'
    && cells[selectedIndex] !== 0
    && !gameComplete;
  const canHint = selectedIndex !== null
    && cellStates[selectedIndex] !== 'clue'
    && cells[selectedIndex] === 0
    && !gameComplete
    && !isCheckingOrHinting;

  // ── Render ───────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-5">

      {/* Header */}
      <div className="card !p-4 flex items-center justify-between gap-4" style={{ backgroundColor: '#4ECDC4' }}>
        <div>
          <h1 className="text-xl font-extrabold" style={{ color: '#1A1A2E' }}>Play Sudoku</h1>
          <p className="text-sm mt-0.5" style={{ color: 'rgba(26,26,46,0.65)' }}>
            Select a puzzle, fill in the cells, and complete the grid.
          </p>
        </div>
        <span className="text-4xl hidden sm:block select-none">🎮</span>
      </div>

      {/* Puzzle selection */}
      {!gameStarted ? (
        <div className="card space-y-4">
          <h2 className="text-sm font-bold" style={{ color: '#1A1A2E' }}>Choose a Puzzle</h2>

          {puzzlesLoading && <p className="text-sm" style={{ color: '#6B7280' }}>Loading puzzles…</p>}
          {puzzlesError && <p className="text-sm" style={{ color: '#E8503A' }}>{puzzlesError}</p>}

          {!puzzlesLoading && !puzzlesError && (
            <div className="flex flex-wrap items-end gap-3">
              <div>
                <label className="block text-xs font-bold mb-1" style={{ color: '#6B7280' }}>Difficulty</label>
                <select value={difficultyFilter}
                  onChange={(e) => {
                    const d = e.target.value as 'easy' | 'medium' | 'hard';
                    setDifficultyFilter(d);
                    const f = puzzles.find((p) => p.difficulty === d);
                    if (f) setSelectedPuzzleId(f.id);
                  }}
                  className="border border-gray-200 rounded-xl px-3 py-2 text-sm bg-white outline-none">
                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-bold mb-1" style={{ color: '#6B7280' }}>Puzzle</label>
                <select value={selectedPuzzleId ?? ''}
                  onChange={(e) => setSelectedPuzzleId(Number(e.target.value))}
                  className="border border-gray-200 rounded-xl px-3 py-2 text-sm bg-white outline-none">
                  {filteredPuzzles.map((p) => (
                    <option key={p.id} value={p.id}>Puzzle #{p.id}</option>
                  ))}
                </select>
              </div>
              <button
                onClick={startGame}
                disabled={selectedPuzzleId === null}
                className="btn-secondary"
              >
                Start Playing
              </button>
            </div>
          )}
        </div>
      ) : (
        /* ── GAME AREA ─────────────────────────────────────────────────────── */
        <div className="flex flex-wrap gap-6 items-start justify-center">

          {/* Left: Grid */}
          <div className="space-y-3">

            {/* Status bar */}
            <div className="flex items-center justify-between gap-4 px-1">
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold uppercase tracking-wide" style={{ color: '#6B7280' }}>
                  Mistakes:
                </span>
                <span className="font-mono font-bold text-sm px-2 py-0.5 rounded-lg"
                  style={{
                    backgroundColor: mistakes > 0 ? 'rgba(232,80,58,0.15)' : 'rgba(78,205,196,0.15)',
                    color: mistakes > 0 ? '#E8503A' : '#32B5AC',
                  }}>
                  {mistakes}
                </span>
              </div>
              <button
                onClick={() => { setGameStarted(false); }}
                className="text-xs underline"
                style={{ color: '#6B7280' }}
              >
                Change Puzzle
              </button>
            </div>

            {/* Sudoku grid */}
            <div
              className="inline-block rounded-2xl overflow-hidden border-2"
              style={{ boxShadow: '0 4px 16px rgba(0,0,0,0.08)', borderColor: 'rgba(26,26,46,0.12)' }}
            >
              <div style={{ display: 'inline-grid', gridTemplateColumns: 'repeat(9, 2.5rem)' }}>
                {cells.map((val, index) => {
                  const row = Math.floor(index / 9);
                  const col = index % 9;
                  const isSelected = index === selectedIndex;
                  const isHighlighted = !isSelected && selectedValue !== 0 && val === selectedValue;
                  return (
                    <PlayCell
                      key={index}
                      value={val}
                      cellState={cellStates[index]}
                      selected={isSelected}
                      highlighted={isHighlighted}
                      onSelect={() => selectCell(index)}
                      row={row}
                      col={col}
                    />
                  );
                })}
              </div>
            </div>

            {/* Reset button */}
            <button onClick={resetGame} className="btn-ghost !px-3 !py-1.5 !text-xs w-full">
              ↩ Reset Puzzle
            </button>
          </div>

          {/* Right: controls */}
          <div className="space-y-5" style={{ minWidth: '240px', maxWidth: '280px' }}>

            {/* Game complete banner */}
            {gameComplete && (
              <div className="rounded-2xl px-5 py-4 text-center space-y-1"
                style={{ backgroundColor: 'rgba(78,205,196,0.2)', border: '2px solid rgba(78,205,196,0.4)' }}>
                <div className="text-3xl">🎉</div>
                <p className="font-extrabold text-base" style={{ color: '#1A1A2E' }}>Puzzle Complete!</p>
                <p className="text-xs" style={{ color: '#6B7280' }}>
                  Finished with {mistakes} mistake{mistakes !== 1 ? 's' : ''}.
                </p>
                <button onClick={() => setGameStarted(false)} className="btn-secondary !px-4 !py-1.5 !text-xs mt-2">
                  New Puzzle
                </button>
              </div>
            )}

            {/* Feedback messages */}
            {errorMessage && !gameComplete && (
              <div className="rounded-xl px-3 py-2 text-xs font-medium"
                style={{ backgroundColor: 'rgba(232,80,58,0.1)', color: '#E8503A', border: '1px solid rgba(232,80,58,0.2)' }}>
                ✗ {errorMessage}
              </div>
            )}
            {hintMessage && !gameComplete && (
              <div className="rounded-xl px-3 py-2 text-xs font-medium"
                style={{ backgroundColor: 'rgba(78,205,196,0.1)', color: '#32B5AC', border: '1px solid rgba(78,205,196,0.2)' }}>
                💡 {hintMessage}
              </div>
            )}

            {/* Number keyboard */}
            {!gameComplete && (
              <div className="space-y-3">
                <p className="text-xs font-bold uppercase tracking-wide px-1" style={{ color: '#6B7280' }}>
                  Numbers
                </p>
                <NumKeyboard
                  counts={numberCounts}
                  onNumber={placeNumber}
                  disabled={selectedIndex === null || cellStates[selectedIndex] === 'clue' || isCheckingOrHinting}
                />
              </div>
            )}

            {/* Action buttons */}
            {!gameComplete && (
              <div className="space-y-2">
                <p className="text-xs font-bold uppercase tracking-wide px-1" style={{ color: '#6B7280' }}>Actions</p>
                <div className="grid grid-cols-3 gap-2">
                  <button
                    onClick={handleUndo}
                    disabled={!canUndo}
                    className="flex flex-col items-center gap-1 py-2.5 rounded-xl border text-xs font-bold transition-all disabled:opacity-40"
                    style={{ backgroundColor: '#fff', borderColor: '#e5e7eb', color: '#1A1A2E' }}
                  >
                    <span className="text-base">↩</span>
                    Undo
                  </button>
                  <button
                    onClick={handleErase}
                    disabled={!canErase}
                    className="flex flex-col items-center gap-1 py-2.5 rounded-xl border text-xs font-bold transition-all disabled:opacity-40"
                    style={{ backgroundColor: '#fff', borderColor: '#e5e7eb', color: '#1A1A2E' }}
                  >
                    <span className="text-base">🗑</span>
                    Erase
                  </button>
                  <button
                    onClick={handleHint}
                    disabled={!canHint}
                    className="flex flex-col items-center gap-1 py-2.5 rounded-xl border text-xs font-bold transition-all disabled:opacity-40"
                    style={{ backgroundColor: '#fff', borderColor: '#e5e7eb', color: '#1A1A2E' }}
                  >
                    <span className="text-base">💡</span>
                    Hint
                  </button>
                </div>
              </div>
            )}

            {/* Legend */}
            <div className="space-y-2 pt-1">
              <p className="text-xs font-bold uppercase tracking-wide px-1" style={{ color: '#6B7280' }}>Legend</p>
              <div className="space-y-1.5">
                {[
                  { color: '#1A1A2E',  bg: '#fafafa',                     label: 'Original clue' },
                  { color: '#4ECDC4',  bg: 'rgba(78,205,196,0.08)',        label: 'Correct entry' },
                  { color: '#E8503A',  bg: 'rgba(232,80,58,0.10)',         label: 'Incorrect entry' },
                  { color: '#32B5AC',  bg: 'rgba(78,205,196,0.12)',        label: 'Hint-filled cell' },
                  { color: '#1A1A2E',  bg: '#FFF0B3',                     label: 'Selected cell' },
                  { color: '#1A1A2E',  bg: 'rgba(245,184,0,0.12)',        label: 'Same number' },
                ].map(({ color, bg, label }) => (
                  <div key={label} className="flex items-center gap-2">
                    <span className="w-5 h-5 rounded-md border border-gray-200 shrink-0 inline-block"
                      style={{ backgroundColor: bg }} />
                    <span className="text-xs" style={{ color: '#6B7280' }}>{label}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
