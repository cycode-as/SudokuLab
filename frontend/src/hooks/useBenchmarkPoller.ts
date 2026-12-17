import { useState, useEffect, useRef } from 'react';
import { getBenchmarkStatus, getBenchmarkResults } from '../api/client';
import type { BenchmarkResultsResponse } from '../types';

interface UseBenchmarkPollerReturn {
  status: 'pending' | 'running' | 'completed' | null;
  results: BenchmarkResultsResponse | null;
  error: string | null;
}

export function useBenchmarkPoller(jobId: string | null): UseBenchmarkPollerReturn {
  const [status, setStatus] = useState<'pending' | 'running' | 'completed' | null>(null);
  const [results, setResults] = useState<BenchmarkResultsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    // Reset state whenever jobId changes
    setStatus(null);
    setResults(null);
    setError(null);

    if (!jobId) {
      return;
    }

    const poll = async () => {
      try {
        const job = await getBenchmarkStatus(jobId);
        setStatus(job.status);

        if (job.status === 'completed') {
          if (intervalRef.current !== null) {
            clearInterval(intervalRef.current);
            intervalRef.current = null;
          }
          try {
            const data = await getBenchmarkResults(jobId);
            setResults(data);
          } catch (resultsErr) {
            setError(resultsErr instanceof Error ? resultsErr.message : 'Failed to fetch benchmark results');
          }
        }
      } catch (statusErr) {
        if (intervalRef.current !== null) {
          clearInterval(intervalRef.current);
          intervalRef.current = null;
        }
        setError(statusErr instanceof Error ? statusErr.message : 'Failed to fetch benchmark status');
      }
    };

    // Start polling immediately, then every 1000ms
    poll();
    intervalRef.current = setInterval(poll, 1000);

    return () => {
      if (intervalRef.current !== null) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, [jobId]);

  return { status, results, error };
}
