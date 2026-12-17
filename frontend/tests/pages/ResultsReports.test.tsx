import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import ResultsReports from '../../src/pages/ResultsReports'

vi.mock('../../src/api/client', () => ({
  getAnalysisSummary: vi.fn(),
  exportCsv: vi.fn(),
}))

import { getAnalysisSummary, exportCsv } from '../../src/api/client'

const mockGetAnalysisSummary = getAnalysisSummary as ReturnType<typeof vi.fn>
const mockExportCsv = exportCsv as ReturnType<typeof vi.fn>

function renderPage() {
  return render(
    <MemoryRouter>
      <ResultsReports />
    </MemoryRouter>,
  )
}

beforeEach(() => {
  mockGetAnalysisSummary.mockReset()
  mockExportCsv.mockReset()
})

describe('ResultsReports', () => {
  it('renders the page heading', async () => {
    mockGetAnalysisSummary.mockResolvedValue({ summary: [] })
    renderPage()
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /results.*reports/i })).toBeInTheDocument()
    })
  })

  it('renders an Export CSV button', async () => {
    mockGetAnalysisSummary.mockResolvedValue({ summary: [] })
    renderPage()
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /export csv/i })).toBeInTheDocument()
    })
  })

  it('shows loading state before summary resolves', () => {
    mockGetAnalysisSummary.mockReturnValue(new Promise(() => {}))
    renderPage()
    expect(screen.getByText(/loading/i)).toBeInTheDocument()
  })

  it('shows empty table when summary is empty', async () => {
    mockGetAnalysisSummary.mockResolvedValue({ summary: [] })
    renderPage()
    await waitFor(() => {
      expect(screen.queryByText(/loading/i)).not.toBeInTheDocument()
    })
  })

  it('shows error message when API call fails', async () => {
    mockGetAnalysisSummary.mockRejectedValue(new Error('Network error'))
    renderPage()
    await waitFor(() => {
      expect(screen.getByText(/failed to load/i)).toBeInTheDocument()
    })
  })

  it('calls exportCsv when Export CSV button is clicked', async () => {
    mockGetAnalysisSummary.mockResolvedValue({ summary: [] })
    // exportCsv returns a Blob
    mockExportCsv.mockResolvedValue(new Blob(['col1,col2\n'], { type: 'text/csv' }))

    // Stub out URL and anchor APIs that jsdom doesn't support
    const createObjectURL = vi.fn(() => 'blob:mock-url')
    const revokeObjectURL = vi.fn()
    Object.defineProperty(window, 'URL', {
      value: { createObjectURL, revokeObjectURL },
      writable: true,
    })

    renderPage()
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /export csv/i })).toBeInTheDocument()
    })

    fireEvent.click(screen.getByRole('button', { name: /export csv/i }))

    await waitFor(() => {
      expect(mockExportCsv).toHaveBeenCalledOnce()
    })
  })
})
