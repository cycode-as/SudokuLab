import { useEffect, useState } from 'react';
import { getAnalysisComparison } from '../api/client';
import AlgorithmCharts from '../components/AlgorithmCharts';

type ComparisonItem = {
  difficulty: string;
  metric_name: string;
  standard: { median: number; average: number; minimum: number; maximum: number };
  mrv:      { median: number; average: number; minimum: number; maximum: number };
};

export default function PerformanceAnalysis() {
  const [comparison, setComparison] = useState<ComparisonItem[]>([]);
  const [loading, setLoading]       = useState(true);
  const [error, setError]           = useState<string | null>(null);

  useEffect(() => {
    getAnalysisComparison()
      .then(({ comparison }) => setComparison(comparison))
      .catch((err: unknown) => setError(err instanceof Error ? err.message : 'Failed to load comparison data.'))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      {/* ── Header ───────────────────────────────────────── */}
      <div className="card bg-teal !rounded-3xl flex items-center justify-between gap-4">
        <div>
          <p className="pill bg-white/40 text-ink mb-1">Charts</p>
          <h1 className="text-2xl font-extrabold text-ink">Performance Analysis</h1>
          <p className="text-sm text-ink/70 mt-0.5">Standard vs MRV across all metrics, grouped by difficulty.</p>
        </div>
        <span className="text-5xl hidden sm:block select-none">📊</span>
      </div>

      {/* ── Legend ───────────────────────────────────────── */}
      <div className="flex gap-4 px-1">
        <span className="flex items-center gap-1.5 text-xs font-semibold text-muted">
          <span className="w-3 h-3 rounded-full bg-amber inline-block" /> Standard
        </span>
        <span className="flex items-center gap-1.5 text-xs font-semibold text-muted">
          <span className="w-3 h-3 rounded-full bg-teal inline-block" /> MRV
        </span>
      </div>

      {/* ── Content ──────────────────────────────────────── */}
      {loading ? (
        <div className="card flex items-center gap-3 text-muted text-sm">
          <svg className="animate-spin h-5 w-5 text-teal" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"/>
          </svg>
          Loading benchmark data…
        </div>
      ) : error ? (
        <div className="card rounded-2xl bg-coral/10 border border-coral/20 text-coral text-sm">{error}</div>
      ) : (
        <AlgorithmCharts comparison={comparison} />
      )}
    </div>
  );
}
