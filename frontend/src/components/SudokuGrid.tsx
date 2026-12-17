import { useEffect, useState } from 'react';
import type { SolveStep, StepType } from '../types';
import { STEP_HIGHLIGHT } from '../hooks/useVisualization';

interface SudokuGridProps {
  initialGrid?: string;
  clueGrid?: string;
  vizGrid?: string;
  currentStep?: SolveStep | null;
  readOnly?: boolean;
  onChange?: (grid: string) => void;
}

function parseGrid(raw: string | undefined): number[] {
  const cells: number[] = new Array(81).fill(0);
  if (!raw) return cells;
  for (let i = 0; i < 81 && i < raw.length; i++) {
    const d = parseInt(raw[i], 10);
    cells[i] = isNaN(d) ? 0 : d;
  }
  return cells;
}

export default function SudokuGrid({
  initialGrid,
  clueGrid,
  vizGrid,
  currentStep,
  readOnly = false,
  onChange,
}: SudokuGridProps) {
  const [cells, setCells] = useState<number[]>(() => parseGrid(initialGrid));
  const [prefilled] = useState<boolean[]>(() =>
    parseGrid(clueGrid ?? initialGrid).map((v) => v !== 0),
  );

  useEffect(() => {
    if (vizGrid === undefined) setCells(parseGrid(initialGrid));
  }, [initialGrid, vizGrid]);

  useEffect(() => {
    if (vizGrid !== undefined) setCells(parseGrid(vizGrid));
  }, [vizGrid]);

  // Use hex value for highlight so it always works regardless of Tailwind purging
  const highlightIndex = currentStep != null ? currentStep.row * 9 + currentStep.col : -1;
  const highlightHex   = currentStep != null
    ? (STEP_HIGHLIGHT[currentStep.step_type as StepType]?.hex ?? '')
    : '';

  function handleChange(index: number, value: string) {
    if (readOnly) return;
    const d = parseInt(value.trim(), 10);
    const newVal = value.trim() === '' || isNaN(d) || d < 1 || d > 9 ? 0 : d;
    const next = [...cells];
    next[index] = newVal;
    setCells(next);
    onChange?.(next.map((v) => (v === 0 ? '0' : String(v))).join(''));
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (readOnly) return;
    const allowed = ['Backspace','Delete','Tab','ArrowLeft','ArrowRight','ArrowUp','ArrowDown'];
    if (allowed.includes(e.key) || (e.key >= '1' && e.key <= '9')) return;
    e.preventDefault();
  }

  return (
    <div
      className="inline-block rounded-2xl overflow-hidden border-2"
      style={{ boxShadow: '0 4px 16px rgba(0,0,0,0.08)', borderColor: 'rgba(26,26,46,0.12)' }}
    >
      <div className="inline-grid grid-cols-9">
        {cells.map((val, index) => {
          const row = Math.floor(index / 9);
          const col = index % 9;

          // 3×3 box borders via inline style for reliability
          const borderRight  = (col === 2 || col === 5) ? '2px solid rgba(26,26,46,0.3)' : '1px solid #e5e7eb';
          const borderBottom = (row === 2 || row === 5) ? '2px solid rgba(26,26,46,0.3)' : '1px solid #e5e7eb';

          const isHighlighted  = index === highlightIndex;
          const isClue         = prefilled[index];
          const isCellReadOnly = readOnly || (isClue && vizGrid === undefined);

          // Text color: clue = bold dark, algo-placed = teal, user-entered = teal
          let color = '#4ECDC4';        // user-entered digits (teal)
          let fontWeight = '600';
          if (isClue) { color = '#1A1A2E'; fontWeight = '800'; }
          else if (vizGrid !== undefined && val !== 0) { color = '#32B5AC'; fontWeight = '700'; }

          const bgColor = isHighlighted && highlightHex
            ? highlightHex
            : isCellReadOnly ? '#f9fafb' : '#ffffff';

          return (
            <input
              key={index}
              type="text"
              inputMode="numeric"
              readOnly={isCellReadOnly}
              value={val === 0 ? '' : String(val)}
              onChange={(e) => handleChange(index, e.target.value)}
              onKeyDown={handleKeyDown}
              style={{
                width: '2.25rem',
                height: '2.25rem',
                textAlign: 'center',
                fontSize: '0.875rem',
                outline: 'none',
                backgroundColor: bgColor,
                borderRight,
                borderBottom,
                borderTop: 'none',
                borderLeft: 'none',
                color,
                fontWeight,
                transition: 'background-color 0.15s',
                cursor: isCellReadOnly ? 'default' : 'text',
              }}
              maxLength={1}
              aria-label={`Cell row ${row + 1} col ${col + 1}`}
            />
          );
        })}
      </div>
    </div>
  );
}
