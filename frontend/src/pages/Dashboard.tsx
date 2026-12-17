import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getAnalysisSummary } from '../api/client'
import type { AggregateStats } from '../types'

const NAV_CARDS = [
  {
    title: 'Play Sudoku',
    to: '/play',
    description: 'Solve puzzles interactively with hints, undo, and answer checking',
    icon: '🎮',
    accent: 'bg-teal',
  },
  {
    title: 'Sudoku Solver',
    to: '/solver',
    description: 'Solve puzzles and watch the algorithm step by step',
    icon: '🧩',
    accent: 'bg-amber',
  },
  {
    title: 'Performance Analysis',
    to: '/analysis',
    description: 'Compare Standard vs MRV across all metrics',
    icon: '📊',
    accent: 'bg-teal',
  },
  {
    title: 'Results & Reports',
    to: '/reports',
    description: 'Browse benchmark tables and export CSV data',
    icon: '📋',
    accent: 'bg-coral',
  },
]

function countUniqueBenchmarkGroups(summary: AggregateStats[]): number {
  const seen = new Set<string>()
  for (const s of summary) seen.add(`${s.algorithm}|${s.difficulty}`)
  return seen.size
}

function getComparisonHighlight(summary: AggregateStats[]): string | null {
  const mrvHard = summary.find(
    (s) => s.algorithm.toLowerCase().includes('mrv') &&
           s.difficulty === 'hard' && s.metric_name === 'recursive_calls',
  )
  const stdHard = summary.find(
    (s) => (s.algorithm.toLowerCase().includes('standard') ||
             s.algorithm.toLowerCase().includes('backtracking')) &&
           s.difficulty === 'hard' && s.metric_name === 'recursive_calls',
  )
  if (!mrvHard || !stdHard) return null
  const diff = stdHard.median - mrvHard.median
  const pct = stdHard.median > 0 ? Math.round((diff / stdHard.median) * 100) : 0
  if (diff > 0) return `MRV uses ${pct}% fewer recursive calls than Standard on hard puzzles.`
  if (diff < 0) return `Standard uses ${Math.abs(pct)}% fewer recursive calls than MRV on hard puzzles.`
  return `Both algorithms have equal recursive calls on hard puzzles.`
}

export default function Dashboard() {
  const [summary, setSummary] = useState<AggregateStats[] | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getAnalysisSummary()
      .then(({ summary }) => setSummary(summary))
      .catch(() => setSummary([]))
      .finally(() => setLoading(false))
  }, [])

  const benchmarkCount = summary ? countUniqueBenchmarkGroups(summary) : 0
  const highlight = summary?.length ? getComparisonHighlight(summary) : null
  const hasData = !!summary?.length

  return (
    <div className="space-y-8">
      {/* ── Hero header ────────────────────────────────────── */}
      <div className="card bg-amber !rounded-3xl flex items-center justify-between gap-6">
        <div>
          <h1 className="text-3xl font-extrabold text-ink leading-tight">
            SudokuLab
          </h1>
          <p className="mt-1 text-ink/70 text-sm max-w-xs">
            Visualize and benchmark Standard vs MRV Backtracking on 30 Sudoku puzzles.
          </p>
        </div>
        <span className="text-7xl select-none hidden sm:block">🔢</span>
      </div>

      {/* ── Stats row ───────────────────────────────────────── */}
      <section>
        <h2 className="text-xs font-bold uppercase tracking-widest text-muted mb-3 px-1">
          Summary
        </h2>
        {loading ? (
          <div className="card flex items-center gap-3 text-muted text-sm">
            <svg className="animate-spin h-5 w-5 text-teal" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"/>
            </svg>
            Loading benchmark data…
          </div>
        ) : !hasData ? (
          <div className="card border-2 border-dashed border-gray-200 text-center text-muted text-sm">
            No benchmark data yet. Run some benchmarks from the Reports page.
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="card border-l-4 border-teal">
              <p className="pill bg-teal/10 text-teal mb-3">Benchmark Groups</p>
              <p className="text-5xl font-extrabold text-ink">{benchmarkCount}</p>
              <p className="mt-1 text-xs text-muted">Unique algorithm × difficulty runs</p>
            </div>
            {highlight && (
              <div className="card border-l-4 border-coral">
                <p className="pill bg-coral/10 text-coral mb-3">Key Finding · Hard Puzzles</p>
                <p className="text-sm text-ink leading-relaxed">{highlight}</p>
              </div>
            )}
          </div>
        )}
      </section>

      {/* ── Navigation cards ────────────────────────────────── */}
      <section>
        <h2 className="text-xs font-bold uppercase tracking-widest text-muted mb-3 px-1">
          Explore
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {NAV_CARDS.map(({ title, to, description, icon, accent }) => (
            <Link
              key={title}
              to={to}
              className="card group flex flex-col gap-4 hover:shadow-card-hover transition-shadow"
            >
              <span className={`w-12 h-12 ${accent} rounded-2xl flex items-center justify-center text-2xl shadow-sm`}>
                {icon}
              </span>
              <div>
                <p className="font-bold text-ink group-hover:text-ink/80">{title}</p>
                <p className="mt-1 text-xs text-muted leading-relaxed">{description}</p>
              </div>
            </Link>
          ))}
        </div>
      </section>
    </div>
  )
}
