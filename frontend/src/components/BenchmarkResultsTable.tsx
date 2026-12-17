import type { AggregateStats } from '../types';

interface BenchmarkResultsTableProps {
  data: AggregateStats[];
}

function formatMetricName(name: string) {
  return name.split('_').map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
}

function fmt(v: number) {
  return Number.isInteger(v) ? v.toLocaleString() : v.toFixed(4);
}

const ALGO_COLORS: Record<string, string> = {
  standard: 'bg-amber/20 text-amber-dark',
  mrv:      'bg-teal/20 text-teal-dark',
};

export default function BenchmarkResultsTable({ data }: BenchmarkResultsTableProps) {
  if (!data.length) {
    return (
      <div className="card border-2 border-dashed border-gray-200 text-center text-muted text-sm py-8">
        No benchmark data available yet.
      </div>
    );
  }

  return (
    <div className="card !p-0 overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 border-b border-gray-100">
              {['Algorithm', 'Difficulty', 'Metric', 'Median', 'Average', 'Min', 'Max'].map((h) => (
                <th key={h} className="px-4 py-3 text-left text-xs font-bold uppercase tracking-wider text-muted first:pl-6 last:pr-6">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.map((row, i) => (
              <tr key={i} className="border-b border-gray-50 hover:bg-gray-50/60 transition-colors">
                <td className="px-4 py-3 pl-6">
                  <span className={`pill ${ALGO_COLORS[row.algorithm.toLowerCase()] ?? 'bg-gray-100 text-muted'}`}>
                    {row.algorithm}
                  </span>
                </td>
                <td className="px-4 py-3 capitalize font-medium text-ink">{row.difficulty}</td>
                <td className="px-4 py-3 text-muted">{formatMetricName(row.metric_name)}</td>
                <td className="px-4 py-3 font-mono font-bold text-ink">{fmt(row.median)}</td>
                <td className="px-4 py-3 font-mono text-muted">{fmt(row.average)}</td>
                <td className="px-4 py-3 font-mono text-muted">{fmt(row.minimum)}</td>
                <td className="px-4 py-3 pr-6 font-mono text-muted">{fmt(row.maximum)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
