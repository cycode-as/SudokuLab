import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import PerformanceAnalysis from '../../src/pages/PerformanceAnalysis'

vi.mock('../../src/api/client', () => ({
  getAnalysisComparison: vi.fn(),
}))

import { getAnalysisComparison } from '../../src/api/client'

const mockGetAnalysisComparison = getAnalysisComparison as ReturnType<typeof vi.fn>

// Recharts uses SVG/canvas sizing that jsdom doesn't support — silence those errors
vi.mock('recharts', async () => {
  const actual = await vi.importActual<typeof import('recharts')>('recharts')
  return {
    ...actual,
    ResponsiveContainer: ({ children }: { children: React.ReactNode }) => (
      <div data-testid="responsive-container">{children}</div>
    ),
  }
})

function renderPage() {
  return render(
    <MemoryRouter>
      <PerformanceAnalysis />
    </MemoryRouter>,
  )
}

beforeEach(() => {
  mockGetAnalysisComparison.mockReset()
})

describe('PerformanceAnalysis', () => {
  it('shows loading state before data resolves', () => {
    mockGetAnalysisComparison.mockReturnValue(new Promise(() => {}))
    renderPage()
    expect(screen.getByText(/loading/i)).toBeInTheDocument()
  })

  it('renders the page heading after data loads', async () => {
    mockGetAnalysisComparison.mockResolvedValue({ comparison: [] })
    renderPage()
    await waitFor(() => {
      expect(
        screen.queryByText(/loading/i),
      ).not.toBeInTheDocument()
    })
  })

  it('shows empty state when comparison data is empty', async () => {
    mockGetAnalysisComparison.mockResolvedValue({ comparison: [] })
    renderPage()
    await waitFor(() => {
      expect(screen.getByText(/no benchmark data available/i)).toBeInTheDocument()
    })
  })

  it('renders AlgorithmCharts when comparison data is present', async () => {
    const comparison = [
      {
        difficulty: 'easy',
        metric_name: 'recursive_calls',
        standard: { median: 100, average: 110, minimum: 90, maximum: 130 },
        mrv: { median: 50, average: 55, minimum: 45, maximum: 65 },
      },
    ]
    mockGetAnalysisComparison.mockResolvedValue({ comparison })
    renderPage()
    await waitFor(() => {
      expect(screen.getByText(/performance analysis/i)).toBeInTheDocument()
    })
    // The charts container should be present
    expect(screen.getByText(/recursive calls/i)).toBeInTheDocument()
  })

  it('shows error message when API call fails', async () => {
    mockGetAnalysisComparison.mockRejectedValue(new Error('Server error'))
    renderPage()
    await waitFor(() => {
      // The page renders err.message directly when err is an Error instance
      expect(screen.getByText(/server error/i)).toBeInTheDocument()
    })
  })
})
