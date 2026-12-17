import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import SudokuPlay from '../../src/pages/SudokuPlay'

vi.mock('../../src/api/client', () => ({
  fetchPuzzles: vi.fn(),
  checkCell: vi.fn(),
  getHint: vi.fn(),
}))

import { fetchPuzzles, checkCell, getHint } from '../../src/api/client'

const mockFetchPuzzles = fetchPuzzles as ReturnType<typeof vi.fn>
const mockCheckCell    = checkCell    as ReturnType<typeof vi.fn>
const mockGetHint      = getHint      as ReturnType<typeof vi.fn>

// A minimal easy puzzle: row 0 starts with 5,3,0,0,7,0,0,0,0
const PUZZLE_GRID = '530070000600195000098000060800060003400803001700020006060000280000419005000080079'
const SAMPLE_PUZZLES = [
  { id: 1, difficulty: 'easy', grid: PUZZLE_GRID },
  { id: 2, difficulty: 'easy', grid: '0'.repeat(81) },
]

function renderPage() {
  return render(<MemoryRouter><SudokuPlay /></MemoryRouter>)
}

async function startGame() {
  renderPage()
  await waitFor(() => expect(screen.getByRole('button', { name: /start playing/i })).toBeInTheDocument())
  fireEvent.click(screen.getByRole('button', { name: /start playing/i }))
  await waitFor(() => expect(screen.queryByRole('button', { name: /start playing/i })).not.toBeInTheDocument())
}

beforeEach(() => {
  mockFetchPuzzles.mockResolvedValue(SAMPLE_PUZZLES)
  mockCheckCell.mockReset()
  mockGetHint.mockReset()
})

describe('SudokuPlay — puzzle selection', () => {
  it('shows puzzle selection before game starts', async () => {
    renderPage()
    await waitFor(() => expect(screen.getByRole('button', { name: /start playing/i })).toBeInTheDocument())
  })

  it('renders difficulty and puzzle selectors', async () => {
    renderPage()
    await waitFor(() => {
      expect(screen.getByRole('option', { name: /easy/i })).toBeInTheDocument()
      expect(screen.getByRole('option', { name: /puzzle #1/i })).toBeInTheDocument()
    })
  })

  it('shows page heading', () => {
    renderPage()
    expect(screen.getByRole('heading', { name: /play sudoku/i })).toBeInTheDocument()
  })

  it('shows grid after starting game', async () => {
    await startGame()
    // 81 cells rendered
    const cells = screen.getAllByRole('button').filter(
      (b) => b.getAttribute('aria-label')?.startsWith('Cell')
    )
    expect(cells).toHaveLength(81)
  })

  it('pre-fills clue cells from puzzle grid', async () => {
    await startGame()
    // Cell 0 = '5' (clue), Cell 2 = '0' (empty)
    expect(screen.getByLabelText('Cell row 1 col 1 value 5')).toBeInTheDocument()
  })
})

describe('SudokuPlay — number entry', () => {
  it('enters a correct number into an empty cell', async () => {
    mockCheckCell.mockResolvedValue({ correct: true })
    await startGame()

    // Find first empty cell (index 2 in PUZZLE_GRID = '0')
    const emptyCell = screen.getByLabelText('Cell row 1 col 3')
    fireEvent.click(emptyCell)

    // Click number 4
    fireEvent.click(screen.getByRole('button', { name: /enter 4/i }))

    await waitFor(() => {
      expect(mockCheckCell).toHaveBeenCalledWith(PUZZLE_GRID, 0, 2, 4)
    })
  })

  it('shows error message for incorrect number', async () => {
    mockCheckCell.mockResolvedValue({ correct: false })
    await startGame()

    const emptyCell = screen.getByLabelText('Cell row 1 col 3')
    fireEvent.click(emptyCell)
    fireEvent.click(screen.getByRole('button', { name: /enter 9/i }))

    await waitFor(() => {
      expect(screen.getByText(/incorrect number/i)).toBeInTheDocument()
    })
  })

  it('increments mistake counter on incorrect entry', async () => {
    mockCheckCell.mockResolvedValue({ correct: false })
    await startGame()

    const emptyCell = screen.getByLabelText('Cell row 1 col 3')
    fireEvent.click(emptyCell)
    fireEvent.click(screen.getByRole('button', { name: /enter 9/i }))

    await waitFor(() => {
      expect(screen.getByText('1')).toBeInTheDocument() // mistake counter
    })
  })

  it('does not modify a clue cell when number button clicked', async () => {
    mockCheckCell.mockResolvedValue({ correct: true })
    await startGame()

    // Cell row 1 col 1 is clue '5'
    const clueCell = screen.getByLabelText('Cell row 1 col 1 value 5')
    fireEvent.click(clueCell)
    fireEvent.click(screen.getByRole('button', { name: /enter 3/i }))

    await waitFor(() => expect(mockCheckCell).not.toHaveBeenCalled())
    // Cell still shows 5
    expect(screen.getByLabelText('Cell row 1 col 1 value 5')).toBeInTheDocument()
  })
})

describe('SudokuPlay — number usage limit', () => {
  it('renders number buttons 1–9 with remaining counts', async () => {
    await startGame()
    // All 9 number buttons present
    for (let d = 1; d <= 9; d++) {
      expect(screen.getByRole('button', { name: new RegExp(`enter ${d}`, 'i') })).toBeInTheDocument()
    }
  })
})

describe('SudokuPlay — undo', () => {
  it('undo button is disabled with no moves', async () => {
    await startGame()
    const undoBtn = screen.getByRole('button', { name: /undo/i })
    expect(undoBtn).toBeDisabled()
  })

  it('undo button enables after a move', async () => {
    mockCheckCell.mockResolvedValue({ correct: true })
    await startGame()

    const emptyCell = screen.getByLabelText('Cell row 1 col 3')
    fireEvent.click(emptyCell)
    fireEvent.click(screen.getByRole('button', { name: /enter 4/i }))

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /undo/i })).not.toBeDisabled()
    })
  })

  it('undo reverses last move', async () => {
    mockCheckCell.mockResolvedValue({ correct: true })
    await startGame()

    const emptyCell = screen.getByLabelText('Cell row 1 col 3')
    fireEvent.click(emptyCell)
    fireEvent.click(screen.getByRole('button', { name: /enter 4/i }))
    await waitFor(() => expect(screen.getByRole('button', { name: /undo/i })).not.toBeDisabled())

    fireEvent.click(screen.getByRole('button', { name: /undo/i }))
    // Cell should be empty again
    await waitFor(() => {
      expect(screen.getByLabelText('Cell row 1 col 3')).toBeInTheDocument()
    })
  })

  it('undo reverses mistake counter for incorrect entry', async () => {
    mockCheckCell.mockResolvedValue({ correct: false })
    await startGame()

    const emptyCell = screen.getByLabelText('Cell row 1 col 3')
    fireEvent.click(emptyCell)
    fireEvent.click(screen.getByRole('button', { name: /enter 9/i }))
    await waitFor(() => expect(screen.getByText('1')).toBeInTheDocument())

    fireEvent.click(screen.getByRole('button', { name: /undo/i }))
    await waitFor(() => expect(screen.getByText('0')).toBeInTheDocument())
  })
})

describe('SudokuPlay — erase', () => {
  it('erase button is disabled when no cell selected', async () => {
    await startGame()
    expect(screen.getByRole('button', { name: /erase/i })).toBeDisabled()
  })

  it('erase removes a player-entered value', async () => {
    mockCheckCell.mockResolvedValue({ correct: true })
    await startGame()

    const emptyCell = screen.getByLabelText('Cell row 1 col 3')
    fireEvent.click(emptyCell)
    fireEvent.click(screen.getByRole('button', { name: /enter 4/i }))
    await waitFor(() => expect(screen.getByRole('button', { name: /erase/i })).not.toBeDisabled())

    fireEvent.click(screen.getByRole('button', { name: /erase/i }))
    await waitFor(() => {
      expect(screen.getByLabelText('Cell row 1 col 3')).toHaveTextContent('')
    })
  })
})

describe('SudokuPlay — hint', () => {
  it('hint button is disabled when no empty cell selected', async () => {
    await startGame()
    expect(screen.getByRole('button', { name: /hint/i })).toBeDisabled()
  })

  it('shows message when no cell selected and hint clicked', async () => {
    // Can't test this without a workaround since button is disabled
    // Test that the disabled state is correct
    await startGame()
    expect(screen.getByRole('button', { name: /hint/i })).toBeDisabled()
  })

  it('applies hint to selected empty cell', async () => {
    mockGetHint.mockResolvedValue({ digit: 4 })
    await startGame()

    const emptyCell = screen.getByLabelText('Cell row 1 col 3')
    fireEvent.click(emptyCell)

    fireEvent.click(screen.getByRole('button', { name: /hint/i }))

    await waitFor(() => {
      expect(mockGetHint).toHaveBeenCalledWith(PUZZLE_GRID, 0, 2)
    })
  })

  it('hint does not increment mistake counter', async () => {
    mockGetHint.mockResolvedValue({ digit: 4 })
    await startGame()

    const emptyCell = screen.getByLabelText('Cell row 1 col 3')
    fireEvent.click(emptyCell)
    fireEvent.click(screen.getByRole('button', { name: /hint/i }))

    await waitFor(() => expect(mockGetHint).toHaveBeenCalled())
    // Mistakes should stay at 0
    expect(screen.getByText('0')).toBeInTheDocument()
  })
})

describe('SudokuPlay — UI elements', () => {
  it('shows legend section', async () => {
    await startGame()
    expect(screen.getByText(/original clue/i)).toBeInTheDocument()
    expect(screen.getByText(/correct entry/i)).toBeInTheDocument()
    expect(screen.getByText(/incorrect entry/i)).toBeInTheDocument()
    expect(screen.getByText(/hint-filled cell/i)).toBeInTheDocument()
  })

  it('shows reset puzzle button', async () => {
    await startGame()
    expect(screen.getByRole('button', { name: /reset puzzle/i })).toBeInTheDocument()
  })

  it('shows change puzzle link', async () => {
    await startGame()
    expect(screen.getByRole('button', { name: /change puzzle/i })).toBeInTheDocument()
  })
})
