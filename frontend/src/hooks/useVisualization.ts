import { useState, useRef, useCallback, useEffect } from 'react';
import type { SolveStep, StepType } from '../types';

export type PlaybackState = 'idle' | 'playing' | 'paused' | 'finished';

// Speed options: label → steps per second
export const SPEED_OPTIONS: { label: string; value: number }[] = [
  { label: '0.5×', value: 0.5 },
  { label: '1×',   value: 1   },
  { label: '2×',   value: 2   },
  { label: '4×',   value: 4   },
];

export interface VisualizationState {
  // Playback
  currentIndex: number;
  totalSteps: number;
  playbackState: PlaybackState;
  speed: number;

  // Grid state at current step (81-char string)
  vizGrid: string;

  // Current step data
  currentStep: SolveStep | null;

  // Controls
  play: () => void;
  pause: () => void;
  stepForward: () => void;
  stepBackward: () => void;
  restart: () => void;
  jumpTo: (index: number) => void;
  setSpeed: (s: number) => void;
}

/**
 * Compute the grid state after applying all steps up to (but not including)
 * index `upTo`, starting from `initialGrid`.
 *
 * Only PLACE and BACKTRACK steps mutate the grid:
 *   PLACE     → set cell to digit
 *   BACKTRACK → set cell to 0 (remove previously placed digit)
 *
 * SELECT_CELL, CHECK_CANDIDATE, DEAD_END, SOLVED, TRY — do not mutate the grid.
 */
function computeGridAtIndex(initialGrid: string, steps: SolveStep[], upTo: number): string {
  const cells = initialGrid.split('').map(Number);
  for (let i = 0; i < upTo; i++) {
    const s = steps[i];
    if (s.step_type === 'PLACE') {
      cells[s.row * 9 + s.col] = s.digit;
    } else if (s.step_type === 'BACKTRACK') {
      cells[s.row * 9 + s.col] = 0;
    }
    // TRY, SELECT_CELL, CHECK_CANDIDATE, DEAD_END, SOLVED → no grid change
  }
  return cells.map(String).join('');
}

export function useVisualization(
  steps: SolveStep[],
  initialGrid: string,
): VisualizationState {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [playbackState, setPlaybackState] = useState<PlaybackState>('idle');
  const [speed, setSpeedState] = useState(1);

  // Mutable refs to avoid stale closures
  const indexRef = useRef(0);
  const speedRef = useRef(1);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const stepsRef = useRef(steps);
  stepsRef.current = steps;

  // Sync ref when state changes
  useEffect(() => {
    indexRef.current = currentIndex;
  }, [currentIndex]);

  // Clear any running timer
  const clearTimer = useCallback(() => {
    if (intervalRef.current !== null) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  }, []);

  // Advance index by 1; transition to finished at the last step
  const advance = useCallback(() => {
    setCurrentIndex((prev) => {
      const total = stepsRef.current.length;
      if (prev >= total - 1) {
        // Already at or past last step
        clearTimer();
        setPlaybackState('finished');
        return prev;
      }
      const next = prev + 1;
      indexRef.current = next;
      if (next >= total - 1) {
        clearTimer();
        setPlaybackState('finished');
      }
      return next;
    });
  }, [clearTimer]);

  const startTimer = useCallback(
    (currentSpeed: number) => {
      clearTimer();
      const delay = Math.round(1000 / currentSpeed);
      intervalRef.current = setInterval(advance, delay);
    },
    [clearTimer, advance],
  );

  const play = useCallback(() => {
    setPlaybackState((prev) => {
      if (prev === 'finished') return prev;
      startTimer(speedRef.current);
      return 'playing';
    });
  }, [startTimer]);

  const pause = useCallback(() => {
    clearTimer();
    setPlaybackState((prev) => (prev === 'playing' ? 'paused' : prev));
  }, [clearTimer]);

  const stepForward = useCallback(() => {
    // If currently playing, pause first then advance
    clearTimer();
    setPlaybackState('paused');
    advance();
  }, [clearTimer, advance]);

  const stepBackward = useCallback(() => {
    clearTimer();
    setPlaybackState((prev) => (prev === 'finished' ? 'paused' : prev === 'playing' ? 'paused' : prev));
    setCurrentIndex((prev) => {
      const next = Math.max(0, prev - 1);
      indexRef.current = next;
      return next;
    });
  }, [clearTimer]);

  const restart = useCallback(() => {
    clearTimer();
    indexRef.current = 0;
    setCurrentIndex(0);
    setPlaybackState('idle');
  }, [clearTimer]);

  const jumpTo = useCallback((index: number) => {
    clearTimer();
    const total = stepsRef.current.length;
    const clamped = Math.max(0, Math.min(total - 1, index));
    indexRef.current = clamped;
    setCurrentIndex(clamped);
    setPlaybackState((prev) =>
      prev === 'playing' ? 'paused' : prev === 'finished' && clamped < total - 1 ? 'paused' : prev,
    );
  }, [clearTimer]);

  const setSpeed = useCallback(
    (s: number) => {
      speedRef.current = s;
      setSpeedState(s);
      setPlaybackState((prev) => {
        if (prev === 'playing') {
          startTimer(s);
        }
        return prev;
      });
    },
    [startTimer],
  );

  // Clean up timer on unmount
  useEffect(() => {
    return () => clearTimer();
  }, [clearTimer]);

  // Compute displayed grid at current index
  const vizGrid = computeGridAtIndex(initialGrid, steps, currentIndex);
  const currentStep = steps.length > 0 && currentIndex < steps.length
    ? steps[currentIndex]
    : null;

  return {
    currentIndex,
    totalSteps: steps.length,
    playbackState,
    speed,
    vizGrid,
    currentStep,
    play,
    pause,
    stepForward,
    stepBackward,
    restart,
    jumpTo,
    setSpeed,
  };
}

// ── Cell highlight colors by step type ───────────────────────────────────────

export const STEP_HIGHLIGHT: Partial<Record<StepType, { bg: string; hex: string; label: string }>> = {
  SELECT_CELL:     { bg: 'bg-teal/40',    hex: 'rgba(78,205,196,0.35)',  label: 'Select Cell'      },
  CHECK_CANDIDATE: { bg: 'bg-amber/50',   hex: 'rgba(245,184,0,0.40)',   label: 'Check Candidate'  },
  TRY:             { bg: 'bg-amber/60',   hex: 'rgba(245,184,0,0.50)',   label: 'Trying'           },
  PLACE:           { bg: 'bg-green-300',  hex: 'rgba(134,239,172,0.80)', label: 'Place'            },
  BACKTRACK:       { bg: 'bg-coral/50',   hex: 'rgba(232,80,58,0.35)',   label: 'Backtrack'        },
  DEAD_END:        { bg: 'bg-orange-300', hex: 'rgba(253,186,116,0.80)', label: 'Dead End'         },
  SOLVED:          { bg: 'bg-teal/30',    hex: 'rgba(78,205,196,0.25)',  label: 'Solved'           },
};
