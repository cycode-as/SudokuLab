import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import VisualizationPlayer from '../../src/components/VisualizationPlayer'
import type { VisualizationState } from '../../src/hooks/useVisualization'
import type { SolveStep } from '../../src/types'

function makeVizState(overrides: Partial<VisualizationState> = {}): VisualizationState {
  return {
    currentIndex: 0,
    totalSteps: 3,
    playbackState: 'idle',
    speed: 1,
    vizGrid: '0'.repeat(81),
    currentStep: null,
    play: vi.fn(),
    pause: vi.fn(),
    stepForward: vi.fn(),
    stepBackward: vi.fn(),
    restart: vi.fn(),
    setSpeed: vi.fn(),
    ...overrides,
  }
}

const SAMPLE_STEP: SolveStep = {
  step_type: 'PLACE',
  row: 0,
  col: 0,
  digit: 5,
  previous_value: 0,
  explanation: 'Placing 5 in Row 1, Col 1.',
}

describe('VisualizationPlayer', () => {
  it('renders a Play button when idle', () => {
    render(<VisualizationPlayer vizState={makeVizState()} />)
    expect(screen.getByRole('button', { name: /play/i })).toBeInTheDocument()
  })

  it('renders a Pause button when playing', () => {
    render(<VisualizationPlayer vizState={makeVizState({ playbackState: 'playing' })} />)
    expect(screen.getByRole('button', { name: /pause/i })).toBeInTheDocument()
  })

  it('renders Step Forward and Step Backward buttons', () => {
    render(<VisualizationPlayer vizState={makeVizState()} />)
    expect(screen.getByTitle('Step Forward')).toBeInTheDocument()
    expect(screen.getByTitle('Step Back')).toBeInTheDocument()
  })

  it('renders Restart button', () => {
    render(<VisualizationPlayer vizState={makeVizState()} />)
    expect(screen.getByTitle('Restart')).toBeInTheDocument()
  })

  it('renders speed buttons with correct labels', () => {
    render(<VisualizationPlayer vizState={makeVizState()} />)
    expect(screen.getByRole('button', { name: /0\.5×/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^1×$/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^2×$/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^4×$/i })).toBeInTheDocument()
  })

  it('shows completion message when finished', () => {
    render(<VisualizationPlayer vizState={makeVizState({ playbackState: 'finished' })} />)
    expect(screen.getByText(/visualization complete/i)).toBeInTheDocument()
  })

  it('does not show completion message when not finished', () => {
    render(<VisualizationPlayer vizState={makeVizState()} />)
    expect(screen.queryByText(/visualization complete/i)).not.toBeInTheDocument()
  })

  it('shows Replay button when finished', () => {
    render(<VisualizationPlayer vizState={makeVizState({ playbackState: 'finished' })} />)
    expect(screen.getByRole('button', { name: /replay/i })).toBeInTheDocument()
  })

  it('does not show Replay button when not finished', () => {
    render(<VisualizationPlayer vizState={makeVizState()} />)
    expect(screen.queryByRole('button', { name: /replay/i })).not.toBeInTheDocument()
  })

  it('displays explanation from currentStep', () => {
    render(
      <VisualizationPlayer
        vizState={makeVizState({ currentStep: SAMPLE_STEP })}
      />
    )
    expect(screen.getByText(/placing 5 in row 1/i)).toBeInTheDocument()
  })

  it('displays step counter as "Step N / Total"', () => {
    render(<VisualizationPlayer vizState={makeVizState({ currentIndex: 1, totalSteps: 5 })} />)
    expect(screen.getByText(/step 2 \/ 5/i)).toBeInTheDocument()
  })

  it('calls play() when Play button is clicked', () => {
    const play = vi.fn()
    render(<VisualizationPlayer vizState={makeVizState({ play })} />)
    fireEvent.click(screen.getByRole('button', { name: /play/i }))
    expect(play).toHaveBeenCalledOnce()
  })

  it('calls pause() when Pause button is clicked during playback', () => {
    const pause = vi.fn()
    render(<VisualizationPlayer vizState={makeVizState({ playbackState: 'playing', pause })} />)
    fireEvent.click(screen.getByRole('button', { name: /pause/i }))
    expect(pause).toHaveBeenCalledOnce()
  })

  it('calls stepForward() when Step button is clicked', () => {
    const stepForward = vi.fn()
    render(<VisualizationPlayer vizState={makeVizState({ stepForward })} />)
    fireEvent.click(screen.getByTitle('Step Forward'))
    expect(stepForward).toHaveBeenCalledOnce()
  })

  it('calls stepBackward() when Back button is clicked', () => {
    const stepBackward = vi.fn()
    render(
      <VisualizationPlayer
        vizState={makeVizState({ currentIndex: 2, stepBackward })}
      />
    )
    fireEvent.click(screen.getByTitle('Step Back'))
    expect(stepBackward).toHaveBeenCalledOnce()
  })

  it('calls restart() when Restart button is clicked', () => {
    const restart = vi.fn()
    render(<VisualizationPlayer vizState={makeVizState({ restart })} />)
    fireEvent.click(screen.getByTitle('Restart'))
    expect(restart).toHaveBeenCalledOnce()
  })

  it('calls setSpeed() when a speed button is clicked', () => {
    const setSpeed = vi.fn()
    render(<VisualizationPlayer vizState={makeVizState({ setSpeed })} />)
    fireEvent.click(screen.getByRole('button', { name: /^2×$/i }))
    expect(setSpeed).toHaveBeenCalledWith(2)
  })

  it('Back button is disabled at index 0', () => {
    render(<VisualizationPlayer vizState={makeVizState({ currentIndex: 0 })} />)
    expect(screen.getByTitle('Step Back')).toBeDisabled()
  })
})
