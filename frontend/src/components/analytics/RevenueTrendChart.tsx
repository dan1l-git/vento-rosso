import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import type { RevenuePoint } from '../../hooks/useAnalyticsData';

interface ForecastPoint {
  forecast_period: string;
  next_month_forecast: number;
}

interface ChartRow {
  month: string;
  revenue: number | null;
  forecast: number | null;
}

// Forecast is a single point only (SMA(3) estimates 1 month ahead, not 3 —
// the "3" in the method name is the averaging window, not the forecast
// horizon). We stitch the dashed line to the solid one by duplicating the
// last actual month into the forecast series with the same value, otherwise
// there'd be a gap between the two lines.
const buildChartData = (data: RevenuePoint[], forecast?: ForecastPoint | null): ChartRow[] => {
  const rows: ChartRow[] = data.map((d) => ({ month: d.month, revenue: d.revenue, forecast: null }));

  if (forecast && rows.length > 0) {
    rows[rows.length - 1] = { ...rows[rows.length - 1], forecast: rows[rows.length - 1].revenue };
    rows.push({ month: forecast.forecast_period, revenue: null, forecast: forecast.next_month_forecast });
  }

  return rows;
};

export const RevenueTrendChart = ({ data, forecast }: { data: RevenuePoint[]; forecast?: ForecastPoint | null }) => {
  const chartData = buildChartData(data, forecast);

  return (
    <ResponsiveContainer width="100%" height="100%">
      <AreaChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
        <defs>
          <linearGradient id="revenueGradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#ef4444" stopOpacity={0.5} />
            <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#52525b" opacity={0.3} vertical={false} />
        <XAxis dataKey="month" stroke="#a1a1aa" fontSize={12} tickLine={false} axisLine={false} />
        <YAxis stroke="#a1a1aa" fontSize={12} tickLine={false} axisLine={false} tickFormatter={(v: number) => `$${(v / 1000).toFixed(0)}k`} width={48} />
        <Tooltip
          contentStyle={{ backgroundColor: '#18181b', border: '1px solid #3f3f46', borderRadius: 8 }}
          labelStyle={{ color: '#f4f4f5', fontWeight: 'bold', marginBottom: 4 }}
          itemStyle={{ color: '#f87171' }}
          formatter={(value, name) => (value == null ? [null, null] : [`$${Number(value).toLocaleString()}`, name])}
        />
        {forecast && <Legend verticalAlign="top" height={28} wrapperStyle={{ fontSize: 12, color: '#a1a1aa' }} />}
        <Area
          type="monotone"
          dataKey="revenue"
          name="Actual"
          stroke="#ef4444"
          strokeWidth={2.5}
          fill="url(#revenueGradient)"
          dot={{ r: 3, fill: '#ef4444', strokeWidth: 0 }}
          activeDot={{ r: 6 }}
        />
        {forecast && (
          <Area
            type="monotone"
            dataKey="forecast"
            name="Forecast"
            stroke="#fca5a5"
            strokeWidth={2.5}
            strokeDasharray="6 4"
            fill="none"
            dot={{ r: 4, fill: '#fca5a5', strokeWidth: 0 }}
          />
        )}
      </AreaChart>
    </ResponsiveContainer>
  );
};
