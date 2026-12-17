import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import SudokuSolver from '../../src/pages/SudokuSolver'

vi.mock('../../src/api/client', () => ({
  fetchPuzzles: vi.fn(),
  validateGrid: vi.fn(),
  solveGrid: vi.fn(),
  visualizeGrid: vi.fn(),
}))

import { fetchPuzzles, validateGrid, solveGrid, visualizeGrid } from '../../src/api/client'

const mockFetchPuzzles = fetchPuzzles as ReturnType<typeof vi.fn>
const mockValidateGrid = validateGrid as ReturnType<typeof vi.fn>
const mockSolveGrid = solveGrid as ReturnType<typeof vi.fn>
const mockVisualizeGrid = visualizeGrid as ReturnType<typeof vi.fn>

const SAMPLE_PUZZLES = [
  { id: 1,  difficulty: 'easy',   grid: '5' + '0'.repeat(80) },
  { id: 2,  difficulty: 'easy',   grid: '3' + '0'.repeat(80) },
  { id: 11, difficulty: 'medium', grid: '7' + '0'.repeat(80) },
  { id: 21, difficulty: 'hard',   grid: '9' + '0'.repeat(80) },
]

function renderPage() {
  return render(
    <MemoryRouter>
      <SudokuSolver />
    </MemoryRouter>,
  )
}

beforeEach(() => {
  mockFetchPuzzles.mockResolvedValue(SAMPLE_PUZZLES)
  mockValidateGrid.mockReset()
  mockSolveGrid.mockReset()
  mockVisualizeGrid.mockReset()
})

describe('SudokuSolver — dataset loading', () => {
  it('shows loading state before puzzles resolve', () => {
    mockFetchPuzzles.mockReturnValue(new Promise(() => {}))
    renderPage()
    expect(screen.getByText(/loading puzzles/i)).toBeInTheDocument()
  })

  it('renders puzzle selector after puzzles load', async () => {
    renderPage()
    await waitFor(() => {
      expect(screen.getByRole('option', { name: /puzzle #1/i })).toBeInTheDocument()
    })
  })

  it('renders difficulty dropdown with Easy, Medium, Hard options', async () => {
    renderPage()
    await waitFor(() => {
      expect(screen.getByRole('option', { name: /easy/i })).toBeInTheDocument()
      expect(screen.getByRole('option', { name: /medium/i })).toBeInTheDocument()
      expect(screen.getByRole('option', { name: /hard/i })).toBeInTheDocument()
    })
  })

  it('filters puzzle list when difficulty changes', async () => {
    renderPage()
    await waitFor(() =>
      expect(screen.getByRole('option', { name: /puzzle #1/i })).toBeInTheDocument(),
    )

    // Switch to medium — puzzle #11 should appear, puzzle #1 should disappear from puzzle selector
    const diffSelect = screen.getByLabelText(/difficulty/i)
    fireEvent.change(diffSelect, { target: { value: 'medium' } })

    await waitFor(() => {
      expect(screen.getByRole('option', { name: /puzzle #11/i })).toBeInTheDocument()
    })
    // Puzzle #1 and #2 (easy) should no longer be in the puzzle selector
    expect(screen.queryByRole('option', { name: /^puzzle #1$/i })).not.toBeInTheDocument()
    expect(screen.queryByRole('option', { name: /^puzzle #2$/i })).not.toBeInTheDocument()
  })

  it('populates grid with 81 cells when Load Puzzle is clicked', async () => {
    renderPage()
    await waitFor(() =>
      expect(screen.getByRole('option', { name: /puzzle #1/i })).toBeInTheDocument(),
    )

    fireEvent.click(screen.getByRole('button', { name: /load puzzle/i }))

    await waitFor(() => {
      const cells = screen.getAllByRole('textbox')
      expect(cells).toHaveLength(81)
    })
  })

  it('populates first cell correctly when puzzle is loaded', async () => {
    renderPage()
    await waitFor(() =>
      expect(screen.getByRole('button', { name: /load puzzle/i })).toBeInTheDocument(),
    )

    fireEvent.click(screen.getByRole('button', { name: /load puzzle/i }))

    await waitFor(() => {
      const cells = screen.getAllByRole('textbox')
      // Puzzle #1 starts with '5' — cell[0] should display '5'
      expect(cells[0]).toHaveValue('5')
    })
  })

  it('shows error message and retry button when fetchPuzzles fails', async () => {
    mockFetchPuzzles.mockRejectedValue(new Error('Network error'))
    renderPage()
    await waitFor(() => {
      expect(screen.getByText(/network error/i)).toBeInTheDocument()
      expect(screen.getByRole('button', { name: /retry/i })).toBeInTheDocument()
    })
  })

  it('shows Random button in predefined mode', async () => {
    renderPage()
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /random/i })).toBeInTheDocument()
    })
  })
})

describe('SudokuSolver — mode switching', () => {
  it('renders Dataset Puzzles and Custom Puzzle mode buttons', async () => {
    renderPage()
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /dataset/i })).toBeInTheDocument()
      expect(screen.getByRole('button', { name: /custom/i })).toBeInTheDocument()
    })
  })

  it('hides puzzle selector in custom mode', async () => {
    renderPage()
    await waitFor(() =>
      expect(screen.getByRole('button', { name: /custom/i })).toBeInTheDocument(),
    )

    fireEvent.click(screen.getByRole('button', { name: /custom/i }))

    expect(screen.queryByRole('button', { name: /load puzzle/i })).not.toBeInTheDocument()
  })
})

describe('SudokuSolver — solver controls', () => {
  it('renders the page heading', async () => {
    renderPage()
    expect(screen.getByRole('heading', { name: /sudoku solver/i })).toBeInTheDocument()
  })

  it('renders 81 grid cells', async () => {
    renderPage()
    // Grid renders immediately with 81 cells (empty grid shown before puzzle load)
    const cells = screen.getAllByRole('textbox')
    expect(cells).toHaveLength(81)
  })

  it('renders Validate, Solve, Visualize, Reset, and Clear Grid buttons', async () => {
    renderPage()
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /validate/i })).toBeInTheDocument()
      expect(screen.getByRole('button', { name: /^solve$/i })).toBeInTheDocument()
      expect(screen.getByRole('button', { name: /visualize/i })).toBeInTheDocument()
      expect(screen.getByRole('button', { name: /reset/i })).toBeInTheDocument()
      expect(screen.getByRole('button', { name: /clear/i })).toBeInTheDocument()
    })
  })

  it('renders algorithm selector dropdown', async () => {
    renderPage()
    await waitFor(() => {
      expect(screen.getByRole('option', { name: /standard backtracking/i })).toBeInTheDocument()
      expect(screen.getByRole('option', { name: /mrv backtracking/i })).toBeInTheDocument()
    })
  })

  it('Solve and Visualize buttons are disabled before validation', async () => {
    renderPage()
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /^solve$/i })).toBeDisabled()
      expect(screen.getByRole('button', { name: /visualize/i })).toBeDisabled()
    })
  })

  it('shows validation success message when puzzle is valid', async () => {
    mockValidateGrid.mockResolvedValue({ valid: true, solution_count: 1 })
    renderPage()

    await waitFor(() =>
      expect(screen.getByRole('button', { name: /validate/i })).toBeInTheDocument(),
    )
    fireEvent.click(screen.getByRole('button', { name: /validate/i }))

    await waitFor(() => {
      expect(screen.getByText(/valid puzzle/i)).toBeInTheDocument()
    })
  })

  it('shows validation warning when puzzle has no solution', async () => {
    mockValidateGrid.mockResolvedValue({ valid: true, solution_count: 0 })
    renderPage()

    await waitFor(() =>
      expect(screen.getByRole('button', { name: /validate/i })).toBeInTheDocument(),
    )
    fireEvent.click(screen.getByRole('button', { name: /validate/i }))

    await waitFor(() => {
      expect(screen.getByText(/no solution exists/i)).toBeInTheDocument()
    })
  })

  it('shows validation warning when puzzle has multiple solutions', async () => {
    mockValidateGrid.mockResolvedValue({ valid: true, solution_count: 2 })
    renderPage()

    await waitFor(() =>
      expect(screen.getByRole('button', { name: /validate/i })).toBeInTheDocument(),
    )
    fireEvent.click(screen.getByRole('button', { name: /validate/i }))

    await waitFor(() => {
      expect(screen.getByText(/multiple solutions exist/i)).toBeInTheDocument()
    })
  })

  it('shows inline error when validate call fails', async () => {
    mockValidateGrid.mockRejectedValue(new Error('Network error'))
    renderPage()

    await waitFor(() =>
      expect(screen.getByRole('button', { name: /validate/i })).toBeInTheDocument(),
    )
    fireEvent.click(screen.getByRole('button', { name: /validate/i }))

    await waitFor(() => {
      expect(screen.getByText(/network error/i)).toBeInTheDocument()
    })
  })

  it('enables Solve button after valid validation and calls solveGrid', async () => {
    mockValidateGrid.mockResolvedValue({ valid: true, solution_count: 1 })
    const solvedGrid = '1'.repeat(81)
    mockSolveGrid.mockResolvedValue({
      solved: true,
      grid: solvedGrid,
      metrics: {
        recursive_calls: 10,
        candidate_placements: 20,
        backtracks: 5,
        dead_ends: 2,
        candidate_checks: 100,
        max_recursion_depth: 8,
        execution_time: 0.001,
      },
    })

    renderPage()

    await waitFor(() =>
      expect(screen.getByRole('button', { name: /validate/i })).toBeInTheDocument(),
    )
    fireEvent.click(screen.getByRole('button', { name: /validate/i }))
    await waitFor(() => expect(screen.getByText(/valid puzzle/i)).toBeInTheDocument())

    const solveBtn = screen.getByRole('button', { name: /^solve$/i })
    expect(solveBtn).not.toBeDisabled()

    fireEvent.click(solveBtn)
    await waitFor(() => {
      expect(mockSolveGrid).toHaveBeenCalledOnce()
    })
  })

  it('displays metrics table after a successful solve', async () => {
    mockValidateGrid.mockResolvedValue({ valid: true, solution_count: 1 })
    mockSolveGrid.mockResolvedValue({
      solved: true,
      grid: '1'.repeat(81),
      metrics: {
        recursive_calls: 10,
        candidate_placements: 20,
        backtracks: 5,
        dead_ends: 2,
        candidate_checks: 100,
        max_recursion_depth: 8,
        execution_time: 0.001,
      },
    })

    renderPage()
    await waitFor(() =>
      expect(screen.getByRole('button', { name: /validate/i })).toBeInTheDocument(),
    )
    fireEvent.click(screen.getByRole('button', { name: /validate/i }))
    await waitFor(() => expect(screen.getByText(/valid puzzle/i)).toBeInTheDocument())
    fireEvent.click(screen.getByRole('button', { name: /^solve$/i }))

    await waitFor(() => {
      expect(screen.getByText(/solve metrics/i)).toBeInTheDocument()
    })
  })
})
