import type { Metrics } from '../types';

interface MetricsTableProps {
  metrics: Metrics;
}

const METRIC_LABELS: { key: keyof Metrics; label: string; icon: string }[] = [
  { key: 'recursive_calls',       label: 'Recursive Calls',       icon: '🔁' },
  { key: 'candidate_placements',  label: 'Candidate Placements',  icon: '📌' },
  { key: 'backtracks',            label: 'Backtracks',            icon: '↩️' },
  { key: 'dead_ends',             label: 'Dead Ends',             icon: '🚫' },
  { key: 'candidate_checks',      label: 'Candidate Checks',      icon: '🔍' },
  { key: 'max_recursion_depth',   label: 'Max Recursion Depth',   icon: '📏' },
  { key: 'execution_time',        label: 'Execution Time',        icon: '⏱️' },
];

export default function MetricsTable({ metrics }: MetricsTableProps) {
  return (
    <div className="rounded-2xl overflow-hidden border border-gray-100 shadow-sm">
      {METRIC_LABELS.map(({ key, label, icon }, i) => (
        <div
          key={key}
          className={`flex items-center justify-between px-5 py-3 ${
            i % 2 === 0 ? 'bg-white' : 'bg-gray-50/60'
          }`}
        >
          <span className="flex items-center gap-2 text-sm text-muted font-medium">
            <span>{icon}</span>
            {label}
          </span>
          <span className="font-mono text-sm font-bold text-ink">
            {key === 'execution_time'
              ? `${(metrics[key] as number).toFixed(6)} s`
              : (metrics[key] as number).toLocaleString()}
          </span>
        </div>
      ))}
    </div>
  );
}
