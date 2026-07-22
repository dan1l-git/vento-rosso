import { useState, useEffect, useContext } from 'react';
import { AuthContext } from '../context/AuthContext';

interface SummaryData {
  financials: {
    total_revenue: number;
    average_check: number;
    total_completed_orders: number;
  };
  cohort: {
    analyzed_users: number;
    average_days_to_first_order: number;
  };
}

interface ForecastData {
  last_month_revenue: number;
  next_month_forecast: number;
  mom_growth_percent: number;
}

export const Analytics = () => {
  const { token } = useContext(AuthContext);

  const [summary, setSummary] = useState<SummaryData | null>(null);
  const [forecast, setForecast] = useState<ForecastData | null>(null);
  const [salesTrendChart, setSalesTrendChart] = useState<string | null>(null);
  const [heatmapChart, setHeatmapChart] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchAnalytics = async () => {
      const headers = { 'Authorization': `Bearer ${token}` };

      try {
        // Паралельний запуск усіх запитів
        const [summaryRes, forecastRes, trendRes, heatmapRes] = await Promise.all([
          fetch('/api/analytics/summary', { headers }),
          fetch('/api/analytics/forecast', { headers }),
          fetch('/api/analytics/charts/sales-trend', { headers }),
          fetch('/api/analytics/charts/options-heatmap', { headers })
        ]);

        // Обробка відповідей з урахуванням обгортки { status: "success", data: { ... } }
        if (summaryRes.ok) {
          const resJson = await summaryRes.json();
          setSummary(resJson.data);
        }
        if (forecastRes.ok) {
          const resJson = await forecastRes.json();
          setForecast(resJson.data);
        }

        // Витягування Base64 з поля image_base64
        if (trendRes.ok) {
          const resJson = await trendRes.json();
          setSalesTrendChart(resJson.data.image_base64);
        }

        if (heatmapRes.ok) {
          const resJson = await heatmapRes.json();
          setHeatmapChart(resJson.data.image_base64);
        }

      } catch (error) {
        console.error("Failed to fetch analytics data", error);
      } finally {
        setLoading(false);
      }
    };

    fetchAnalytics();
  }, [token]);

  if (loading) return <div className="text-center py-20 text-gray-500 text-xl font-bold">Loading Business Intelligence...</div>;

  return (
    <div className="max-w-7xl mx-auto p-6 bg-white rounded-xl shadow-lg border border-gray-100">

      <div className="mb-8">
        <h1 className="text-3xl font-bold text-zinc-900 mb-2">Business Analytics</h1>
        <p className="text-gray-500">Real-time metrics and Server-Side generated visualizations.</p>
      </div>

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">

        {/* Total Revenue Card */}
        <div className="p-6 bg-zinc-900 rounded-xl shadow-sm text-white">
          <h3 className="text-gray-400 font-medium mb-1">Total Revenue</h3>
          <div className="text-4xl font-bold mb-2">
            ${summary?.financials?.total_revenue?.toLocaleString() || '0'}
          </div>
          {forecast && (
            <div className={`text-sm font-bold flex items-center gap-1 ${forecast.mom_growth_percent >= 0 ? 'text-green-400' : 'text-red-400'}`}>
              {forecast.mom_growth_percent >= 0 ? '↑' : '↓'}
              {Math.abs(forecast.mom_growth_percent)}% MoM Growth
            </div>
          )}
        </div>

        {/* Average Check Card */}
        <div className="p-6 bg-gray-50 border border-gray-200 rounded-xl shadow-sm">
          <h3 className="text-gray-500 font-medium mb-1">Average Check</h3>
          <div className="text-4xl font-bold text-zinc-900 mb-2">
            ${summary?.financials?.average_check?.toLocaleString() || '0'}
          </div>
          <div className="text-sm text-gray-500 font-medium">
            Based on {summary?.financials?.total_completed_orders || 0} completed orders
          </div>
        </div>

        {/* Cohort Analysis Card */}
        <div className="p-6 bg-gray-50 border border-gray-200 rounded-xl shadow-sm">
          <h3 className="text-gray-500 font-medium mb-1">Time-to-First-Order</h3>
          <div className="text-4xl font-bold text-zinc-900 mb-2">
            {summary?.cohort?.average_days_to_first_order || '0'} <span className="text-lg text-gray-400">days</span>
          </div>
          <div className="text-sm text-gray-500 font-medium">
            Cohort size: {summary?.cohort?.analyzed_users || 0} users
          </div>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">

        {/* Sales Trend Chart */}
        <div className="border border-gray-200 rounded-xl p-4 bg-gray-50 shadow-sm flex flex-col items-center">
          <h3 className="text-lg font-bold text-zinc-900 w-full mb-4">Sales Trend (SMA Forecast)</h3>
          {salesTrendChart ? (
            <img
              src={`data:image/png;base64,${salesTrendChart}`}
              alt="Sales Trend"
              className="max-w-full h-auto rounded-md shadow-sm border border-gray-100"
            />
          ) : (
            <div className="text-gray-400 py-20">Not enough data to render chart</div>
          )}
        </div>

        {/* Options Heatmap Chart */}
        <div className="border border-gray-200 rounded-xl p-4 bg-gray-50 shadow-sm flex flex-col items-center">
          <h3 className="text-lg font-bold text-zinc-900 w-full mb-4">Options Co-occurrence Heatmap</h3>
          {heatmapChart ? (
            <img
              src={`data:image/png;base64,${heatmapChart}`}
              alt="Options Heatmap"
              className="max-w-full h-auto rounded-md shadow-sm border border-gray-100"
            />
          ) : (
            <div className="text-gray-400 py-20">Not enough data to render chart</div>
          )}
        </div>

      </div>
    </div>
  );
};