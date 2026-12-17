import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import Dashboard from '../../src/pages/Dashboard'

// Mock the API client module
vi.mock('../../src/api/client', () => ({
  getAnalysisSummary: vi.fn(),
  fetchPuzzles: vi.fn(),
}))

import { getAnalysisSummary } from '../../src/api/client'

const mockGetAnalysisSummary = getAnalysisSummary as ReturnType<typeof vi.fn>

function renderDashboard() {
  return render(
    <MemoryRouter>
      <Dashboard />
    </MemoryRouter>,
  )
}

beforeEach(() => {
  mockGetAnalysisSummary.mockResolvedValue({ summary: [] })
})

describe('Dashboard', () => {
  it('renders the Dashboard heading', async () => {
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /sudokulab/i })).toBeInTheDocument()
    })
  })

  it('renders Sudoku Solver nav card', async () => {
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText('Sudoku Solver')).toBeInTheDocument()
    })
  })

  it('renders Performance Analysis nav card', async () => {
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText('Performance Analysis')).toBeInTheDocument()
    })
  })

  it('shows loading state before data resolves', () => {
    // Keep the promise pending so we see the loading state
    mockGetAnalysisSummary.mockReturnValue(new Promise(() => {}))
    renderDashboard()
    expect(screen.getByText(/loading/i)).toBeInTheDocument()
  })
})
