import {
  BarChart, Bar, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer,
} from 'recharts';

interface ComparisonItem {
  difficulty: string;
  metric_name: string;
  standard: { median: number; average: number; minimum: number; maximum: number };
  mrv:      { median: number; average: number; minimum: number; maximum: number };
}

interface AlgorithmChartsProps {
  comparison: ComparisonItem[];
  metric?: string;
}

const ALL_METRICS = [
  'recursive_calls', 'candidate_placements', 'backtracks',
  'dead_ends', 'candidate_checks', 'max_recursion_depth', 'execution_time',
];
const DIFFICULTY_ORDER = ['easy', 'medium', 'hard'];

function formatMetricName(m: string) {
  return m.split('_').map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
}

function buildChartData(comparison: ComparisonItem[], metricName: string) {
  const rows = comparison.filter((r) => r.metric_name === metricName);
  return DIFFICULTY_ORDER
    .map((d) => {
      const row = rows.find((r) => r.difficulty === d);
      return { difficulty: d.charAt(0).toUpperCase() + d.slice(1), standard: row?.standard.median ?? 0, mrv: row?.mrv.median ?? 0 };
    })
    .filter((pt) => rows.some((r) => r.difficulty === pt.difficulty.toLowerCase()));
}

function SingleChart({ metricName, data }: { metricName: string; data: ReturnType<typeof buildChartData> }) {
  return (
    <div className="card">
      <h3 className="text-sm font-bold text-ink mb-4">{formatMetricName(metricName)}</h3>
      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={data} margin={{ top: 4, right: 16, left: 0, bottom: 4 }} barCategoryGap="30%">
          <XAxis dataKey="difficulty" tick={{ fontSize: 12, fill: '#6B7280' }} axisLine={false} tickLine={false} />
          <YAxis tick={{ fontSize: 11, fill: '#6B7280' }} axisLine={false} tickLine={false} width={48} />
          <Tooltip
            contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 4px 16px rgba(0,0,0,0.1)', fontSize: 12 }}
            cursor={{ fill: 'rgba(0,0,0,0.04)' }}
          />
          <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 12 }} />
          <Bar dataKey="standard" name="Standard" fill="#F5B800" radius={[6, 6, 0, 0]} />
          <Bar dataKey="mrv"      name="MRV"      fill="#4ECDC4" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export default function AlgorithmCharts({ comparison, metric }: AlgorithmChartsProps) {
  const empty = (
    <div className="card flex items-center justify-center h-32 text-muted text-sm">
      No benchmark data available
    </div>
  );

  if (!comparison?.length) return empty;

  if (metric) {
    const data = buildChartData(comparison, metric);
    return data.length ? <SingleChart metricName={metric} data={data} /> : empty;
  }

  const metricsToRender = ALL_METRICS.filter((m) => comparison.some((r) => r.metric_name === m));
  if (!metricsToRender.length) return empty;

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
      {metricsToRender.map((m) => (
        <SingleChart key={m} metricName={m} data={buildChartData(comparison, m)} />
      ))}
    </div>
  );
}
