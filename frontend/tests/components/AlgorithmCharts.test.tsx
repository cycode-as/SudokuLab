import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import AlgorithmCharts from '../../src/components/AlgorithmCharts'

// Recharts uses ResizeObserver and SVG APIs that jsdom doesn't fully support.
// Replace ResponsiveContainer with a plain div so BarChart children render.
vi.mock('recharts', async () => {
  const actual = await vi.importActual<typeof import('recharts')>('recharts')
  return {
    ...actual,
    ResponsiveContainer: ({ children }: { children: React.ReactNode }) => (
      <div data-testid="responsive-container">{children}</div>
    ),
  }
})

const SAMPLE_COMPARISON = [
  {
    difficulty: 'easy',
    metric_name: 'recursive_calls',
    standard: { median: 320, average: 340, minimum: 300, maximum: 380 },
    mrv: { median: 120, average: 130, minimum: 110, maximum: 150 },
  },
  {
    difficulty: 'medium',
    metric_name: 'recursive_calls',
    standard: { median: 1200, average: 1250, minimum: 1100, maximum: 1400 },
    mrv: { median: 400, average: 420, minimum: 380, maximum: 460 },
  },
]

describe('AlgorithmCharts', () => {
  it('renders a chart container when comparison data is provided', () => {
    render(<AlgorithmCharts comparison={SAMPLE_COMPARISON} />)
    expect(screen.getAllByTestId('responsive-container').length).toBeGreaterThan(0)
  })

  it('renders a BarChart for the specified metric', () => {
    render(<AlgorithmCharts comparison={SAMPLE_COMPARISON} metric="recursive_calls" />)
    expect(screen.getByTestId('responsive-container')).toBeInTheDocument()
  })

  it('shows metric name label for a single metric chart', () => {
    render(<AlgorithmCharts comparison={SAMPLE_COMPARISON} metric="recursive_calls" />)
    expect(screen.getByText(/recursive calls/i)).toBeInTheDocument()
  })

  it('renders charts for all metrics present in comparison data', () => {
    const multiMetric = [
      ...SAMPLE_COMPARISON,
      {
        difficulty: 'easy',
        metric_name: 'backtracks',
        standard: { median: 80, average: 85, minimum: 70, maximum: 95 },
        mrv: { median: 30, average: 32, minimum: 25, maximum: 40 },
      },
    ]
    render(<AlgorithmCharts comparison={multiMetric} />)
    expect(screen.getAllByTestId('responsive-container').length).toBeGreaterThanOrEqual(2)
  })

  it('shows empty state when comparison array is empty', () => {
    render(<AlgorithmCharts comparison={[]} />)
    expect(screen.getByText(/no benchmark data available/i)).toBeInTheDocument()
  })

  it('shows empty state when specified metric has no data', () => {
    render(<AlgorithmCharts comparison={SAMPLE_COMPARISON} metric="execution_time" />)
    expect(screen.getByText(/no benchmark data available/i)).toBeInTheDocument()
  })

  it('renders a chart container for the recursive_calls metric with correct heading', () => {
    render(
      <AlgorithmCharts comparison={SAMPLE_COMPARISON} metric="recursive_calls" />,
    )
    // The chart heading is rendered by the component (not by Recharts internals)
    expect(screen.getByText(/recursive calls/i)).toBeInTheDocument()
    expect(screen.getByTestId('responsive-container')).toBeInTheDocument()
  })
})
