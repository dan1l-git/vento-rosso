import { useState, useEffect } from 'react';
import { io, Socket } from 'socket.io-client';
import { apiFetch } from '../utils/apiFetch';

export interface FinancialsSummary {
  total_revenue: number;
  average_check: number;
  total_completed_orders: number;
}

export interface CohortSummary {
  analyzed_users: number;
  average_days_to_first_order: number;
}

export interface ForecastData {
  last_month_revenue: number;
  next_month_forecast: number;
  forecast_period: string;
  mom_growth_percent: number;
}

export interface RevenuePoint {
  month: string;
  revenue: number;
}

export interface RevenueVsTarget {
  target: number;
  actual: number;
  percent_of_target: number;
  period: string;
  status: 'on_track' | 'at_risk' | 'off_track';
}

interface AnalyticsUpdatePayload {
  financials: FinancialsSummary;
  revenue_vs_target: RevenueVsTarget;
  latest_point: RevenuePoint;
}

// REST — початкове повне завантаження; Socket.io ('analytics_update') — лише
// дельта при завершенні замовлення, домерджується в локальний стан без рефетчу.
export function useAnalyticsData() {
  const [financials, setFinancials] = useState<FinancialsSummary | null>(null);
  const [cohort, setCohort] = useState<CohortSummary | null>(null);
  const [forecast, setForecast] = useState<ForecastData | null>(null);
  const [revenueSeries, setRevenueSeries] = useState<RevenuePoint[]>([]);
  const [target, setTarget] = useState<RevenueVsTarget | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchAnalytics = async () => {
      try {
        const [summaryRes, forecastRes, seriesRes, targetRes] = await Promise.all([
          apiFetch('/api/analytics/summary'),
          apiFetch('/api/analytics/forecast'),
          apiFetch('/api/analytics/revenue-timeseries'),
          apiFetch('/api/analytics/revenue-vs-target'),
        ]);

        if (summaryRes.ok) {
          const { data } = await summaryRes.json();
          setFinancials(data.financials);
          setCohort(data.cohort);
        }
        if (forecastRes.ok) {
          const { data } = await forecastRes.json();
          setForecast(data);
        }
        if (seriesRes.ok) {
          const { data } = await seriesRes.json();
          setRevenueSeries(data.series);
        }
        if (targetRes.ok) {
          const { data } = await targetRes.json();
          setTarget(data);
        }
      } catch (error) {
        console.error('Failed to fetch analytics data', error);
      } finally {
        setLoading(false);
      }
    };

    fetchAnalytics();

    // transports: ['polling'] — the WebSocket upgrade crashes with a
    // ConnectionError under this project's dev server (Werkzeug via
    // socketio.run(), threading async_mode); the client silently
    // reconnects on a new session after the failed upgrade, and the
    // broadcast ends up targeting the orphaned pre-upgrade session
    // instead of the live one. Staying on long-polling avoids that
    // broken code path entirely. See order_service.py for the emit side.
    const socket: Socket = io('http://127.0.0.1:5001', {
      auth: { token: localStorage.getItem('access_token') },
      autoConnect: true,
      transports: ['polling'],
    });

    socket.on('analytics_update', (payload: AnalyticsUpdatePayload) => {
      setFinancials((prev) => (prev ? { ...prev, ...payload.financials } : payload.financials));
      setTarget(payload.revenue_vs_target);
      setRevenueSeries((prev) => {
        const idx = prev.findIndex((p) => p.month === payload.latest_point.month);
        if (idx === -1) return [...prev, payload.latest_point];
        const next = [...prev];
        next[idx] = payload.latest_point;
        return next;
      });
    });

    return () => {
      socket.disconnect();
    };
  }, []);

  const updateTarget = async (monthlyTarget: number): Promise<boolean> => {
    try {
      const res = await apiFetch('/api/analytics/target', {
        method: 'PATCH',
        body: { monthly_target: monthlyTarget },
      });
      if (res.ok) {
        const { data } = await res.json();
        setTarget(data);
        return true;
      }
      return false;
    } catch (error) {
      console.error('Failed to update target', error);
      return false;
    }
  };

  return { financials, cohort, forecast, revenueSeries, target, loading, updateTarget };
}
