import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { renderHook, act } from '@testing-library/react'
import { useBenchmarkPoller } from '../../src/hooks/useBenchmarkPoller'

// Mock the API client functions
vi.mock('../../src/api/client', () => ({
  getBenchmarkStatus: vi.fn(),
  getBenchmarkResults: vi.fn(),
}))

import { getBenchmarkStatus, getBenchmarkResults } from '../../src/api/client'

const mockGetBenchmarkStatus = getBenchmarkStatus as ReturnType<typeof vi.fn>
const mockGetBenchmarkResults = getBenchmarkResults as ReturnType<typeof vi.fn>

beforeEach(() => {
  vi.useFakeTimers()
  mockGetBenchmarkStatus.mockReset()
  mockGetBenchmarkResults.mockReset()
})

afterEach(() => {
  vi.useRealTimers()
})

describe('useBenchmarkPoller', () => {
  it('returns null status when no jobId is provided', () => {
    const { result } = renderHook(() => useBenchmarkPoller(null))
    expect(result.current.status).toBeNull()
  })

  it('polls and updates status to running', async () => {
    mockGetBenchmarkStatus.mockResolvedValue({ status: 'running' })

    const { result } = renderHook(() => useBenchmarkPoller('job-1'))

    // Let the initial poll resolve
    await act(async () => {
      await Promise.resolve()
    })

    expect(result.current.status).toBe('running')
  })

  it('stops polling when status becomes completed', async () => {
    const mockResults = { results: [], job_id: 'job-1' }
    mockGetBenchmarkStatus.mockResolvedValue({ status: 'completed' })
    mockGetBenchmarkResults.mockResolvedValue(mockResults)

    const { result } = renderHook(() => useBenchmarkPoller('job-1'))

    // Resolve initial poll
    await act(async () => {
      await Promise.resolve()
      await Promise.resolve() // second tick for getBenchmarkResults
    })

    expect(result.current.status).toBe('completed')
    expect(result.current.results).toEqual(mockResults)

    // Advance timers — getBenchmarkStatus should NOT be called again
    const callCount = mockGetBenchmarkStatus.mock.calls.length

    await act(async () => {
      vi.advanceTimersByTime(3000)
      await Promise.resolve()
    })

    // No additional poll calls after completion
    expect(mockGetBenchmarkStatus.mock.calls.length).toBe(callCount)
  })

  it('fetches results once status is completed', async () => {
    const mockResults = { results: [{ algorithm: 'standard', difficulty: 'easy' }], job_id: 'job-2' }
    mockGetBenchmarkStatus.mockResolvedValue({ status: 'completed' })
    mockGetBenchmarkResults.mockResolvedValue(mockResults)

    const { result } = renderHook(() => useBenchmarkPoller('job-2'))

    await act(async () => {
      await Promise.resolve()
      await Promise.resolve()
    })

    expect(result.current.results).toEqual(mockResults)
    expect(result.current.error).toBeNull()
  })

  it('sets error when getBenchmarkStatus rejects', async () => {
    mockGetBenchmarkStatus.mockRejectedValue(new Error('Network error'))

    const { result } = renderHook(() => useBenchmarkPoller('job-err'))

    await act(async () => {
      await Promise.resolve()
    })

    expect(result.current.error).toBe('Network error')
  })
})
