import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { renderHook, act } from '@testing-library/react'
import { useVisualization } from '../../src/hooks/useVisualization'
import type { SolveStep } from '../../src/types'

function makeStep(overrides: Partial<SolveStep> = {}): SolveStep {
  return {
    step_type: 'PLACE',
    row: 0,
    col: 0,
    digit: 5,
    previous_value: 0,
    explanation: 'test step',
    ...overrides,
  }
}

const INITIAL_GRID = '0'.repeat(81)

// Three-step sequence: SELECT, PLACE row0col0 digit5, SOLVED
const THREE_STEPS: SolveStep[] = [
  makeStep({ step_type: 'SELECT_CELL', digit: 0, row: 0, col: 0, explanation: 'select' }),
  makeStep({ step_type: 'PLACE',       digit: 5, row: 0, col: 0, explanation: 'place 5', previous_value: 0 }),
  makeStep({ step_type: 'SOLVED',      digit: 0, row: 0, col: 0, explanation: 'solved' }),
]

describe('useVisualization', () => {
  beforeEach(() => { vi.useFakeTimers() })
  afterEach(() => { vi.useRealTimers() })

  it('starts at index 0 with idle state', () => {
    const { result } = renderHook(() => useVisualization(THREE_STEPS, INITIAL_GRID))
    expect(result.current.currentIndex).toBe(0)
    expect(result.current.playbackState).toBe('idle')
  })

  it('stepForward advances currentIndex by 1', () => {
    const { result } = renderHook(() => useVisualization(THREE_STEPS, INITIAL_GRID))
    act(() => { result.current.stepForward() })
    expect(result.current.currentIndex).toBe(1)
  })

  it('stepBackward decrements currentIndex', () => {
    const { result } = renderHook(() => useVisualization(THREE_STEPS, INITIAL_GRID))
    act(() => { result.current.stepForward() })
    act(() => { result.current.stepBackward() })
    expect(result.current.currentIndex).toBe(0)
  })

  it('stepBackward does not go below 0', () => {
    const { result } = renderHook(() => useVisualization(THREE_STEPS, INITIAL_GRID))
    act(() => { result.current.stepBackward() })
    expect(result.current.currentIndex).toBe(0)
  })

  it('restart returns to index 0', () => {
    const { result } = renderHook(() => useVisualization(THREE_STEPS, INITIAL_GRID))
    act(() => { result.current.stepForward() })
    act(() => { result.current.stepForward() })
    act(() => { result.current.restart() })
    expect(result.current.currentIndex).toBe(0)
    expect(result.current.playbackState).toBe('idle')
  })

  it('play transitions state to playing', () => {
    const { result } = renderHook(() => useVisualization(THREE_STEPS, INITIAL_GRID))
    act(() => { result.current.play() })
    expect(result.current.playbackState).toBe('playing')
  })

  it('pause transitions state from playing to paused', () => {
    const { result } = renderHook(() => useVisualization(THREE_STEPS, INITIAL_GRID))
    act(() => { result.current.play() })
    act(() => { result.current.pause() })
    expect(result.current.playbackState).toBe('paused')
  })

  it('play auto-advances index over time', () => {
    const { result } = renderHook(() => useVisualization(THREE_STEPS, INITIAL_GRID))
    act(() => { result.current.play() })
    act(() => { vi.advanceTimersByTime(1100) }) // 1 second delay at speed 1
    expect(result.current.currentIndex).toBeGreaterThan(0)
  })

  it('transitions to finished at the last step', () => {
    const { result } = renderHook(() => useVisualization(THREE_STEPS, INITIAL_GRID))
    act(() => { result.current.play() })
    act(() => { vi.advanceTimersByTime(10000) }) // advance past all steps
    expect(result.current.playbackState).toBe('finished')
  })

  it('setSpeed changes the speed value', () => {
    const { result } = renderHook(() => useVisualization(THREE_STEPS, INITIAL_GRID))
    act(() => { result.current.setSpeed(4) })
    expect(result.current.speed).toBe(4)
  })

  it('currentStep returns the step at currentIndex', () => {
    const { result } = renderHook(() => useVisualization(THREE_STEPS, INITIAL_GRID))
    expect(result.current.currentStep).toEqual(THREE_STEPS[0])
    act(() => { result.current.stepForward() })
    expect(result.current.currentStep).toEqual(THREE_STEPS[1])
  })

  it('vizGrid reflects PLACE step — cell gets the placed digit', () => {
    const { result } = renderHook(() => useVisualization(THREE_STEPS, INITIAL_GRID))
    // Before stepping past index 1 (PLACE), the grid should be all zeros
    expect(result.current.vizGrid[0]).toBe('0')
    // Step to index 1 (PLACE step), then advance past it to index 2
    act(() => { result.current.stepForward() }) // → index 1 (PLACE displayed)
    act(() => { result.current.stepForward() }) // → index 2 (past PLACE, grid has 5)
    // After advancing past the PLACE step, cell 0 should be '5'
    expect(result.current.vizGrid[0]).toBe('5')
  })

  it('vizGrid reverts cell on BACKTRACK step', () => {
    const steps: SolveStep[] = [
      makeStep({ step_type: 'PLACE',     digit: 5, row: 0, col: 0, previous_value: 0 }),
      makeStep({ step_type: 'BACKTRACK', digit: 5, row: 0, col: 0, previous_value: 5 }),
      makeStep({ step_type: 'SOLVED',    digit: 0, row: 0, col: 0 }),
    ]
    const { result } = renderHook(() => useVisualization(steps, INITIAL_GRID))
    // Advance past PLACE and BACKTRACK steps
    act(() => { result.current.stepForward() }) // → 1
    act(() => { result.current.stepForward() }) // → 2 (past BACKTRACK, cell cleared)
    expect(result.current.vizGrid[0]).toBe('0')
  })

  it('totalSteps equals steps array length', () => {
    const { result } = renderHook(() => useVisualization(THREE_STEPS, INITIAL_GRID))
    expect(result.current.totalSteps).toBe(3)
  })

  it('handles empty steps array gracefully', () => {
    const { result } = renderHook(() => useVisualization([], INITIAL_GRID))
    expect(result.current.currentIndex).toBe(0)
    expect(result.current.currentStep).toBeNull()
    act(() => { result.current.stepForward() })
    expect(result.current.currentIndex).toBe(0)
  })
})
