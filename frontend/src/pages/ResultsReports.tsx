import { useEffect, useState } from 'react';
import { getAnalysisSummary, exportCsv } from '../api/client';
import BenchmarkResultsTable from '../components/BenchmarkResultsTable';
import type { AggregateStats } from '../types';

export default function ResultsReports() {
  const [summary, setSummary]       = useState<AggregateStats[]>([]);
  const [loading, setLoading]       = useState(true);
  const [error, setError]           = useState<string | null>(null);
  const [exporting, setExporting]   = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);

  useEffect(() => {
    getAnalysisSummary()
      .then(({ summary }) => setSummary(summary))
      .catch(() => setError('Failed to load analysis summary.'))
      .finally(() => setLoading(false));
  }, []);

  async function handleExportCsv() {
    setExporting(true); setExportError(null);
    try {
      const blob = await exportCsv();
      const url  = URL.createObjectURL(blob);
      const a    = document.createElement('a');
      a.href = url; a.download = 'sudokulab_results.csv'; a.click();
      URL.revokeObjectURL(url);
    } catch {
      setExportError('Failed to export CSV.');
    } finally {
      setExporting(false);
    }
  }

  return (
    <div className="space-y-6">
      {/* ── Header ───────────────────────────────────────── */}
      <div className="card bg-coral !rounded-3xl flex items-center justify-between gap-4">
        <div>
          <p className="pill bg-white/40 text-white mb-1">Reports</p>
          <h1 className="text-2xl font-extrabold text-white">Results &amp; Reports</h1>
          <p className="text-sm text-white/80 mt-0.5">View benchmark tables and export your data as CSV.</p>
        </div>
        <span className="text-5xl hidden sm:block select-none">📋</span>
      </div>

      {/* ── Export button ────────────────────────────────── */}
      <div className="flex items-center gap-4">
        <button
          onClick={handleExportCsv}
          disabled={exporting}
          className="btn-primary flex items-center gap-2"
        >
          {exporting
            ? <><svg className="animate-spin h-4 w-4" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"/></svg> Exporting…</>
            : '⬇️ Export CSV'
          }
        </button>
        {exportError && <span className="text-sm text-coral font-medium">{exportError}</span>}
      </div>

      {/* ── Table ────────────────────────────────────────── */}
      {loading ? (
        <div className="card flex items-center gap-3 text-muted text-sm">
          <svg className="animate-spin h-5 w-5 text-teal" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"/>
          </svg>
          Loading…
        </div>
      ) : error ? (
        <div className="card rounded-2xl bg-coral/10 border border-coral/20 text-coral text-sm">{error}</div>
      ) : (
        <BenchmarkResultsTable data={summary} />
      )}
    </div>
  );
}
