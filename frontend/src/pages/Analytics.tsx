import { useState } from 'react';
import { useAnalyticsData } from '../hooks/useAnalyticsData';
import { BentoGrid, type BentoCardConfig } from '../components/analytics/BentoGrid';
import { RevenueTrendChart } from '../components/analytics/RevenueTrendChart';
import { RevenueVsTargetGauge } from '../components/analytics/RevenueVsTargetGauge';

export const Analytics = () => {
  const { financials, cohort, forecast, revenueSeries, target, loading, updateTarget } = useAnalyticsData();
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const handleCardClick = (id: string) => {
    setExpandedId((prev) => (prev === id ? null : id));
  };

  if (loading) return <div className="text-center py-20 text-gray-500 text-xl font-bold">Loading Business Intelligence...</div>;

  const cards: BentoCardConfig[] = [
    {
      id: 'revenue',
      title: 'Total Revenue',
      expandable: revenueSeries.length > 0,
      dark: true,
      compactContent: (isAnyExpanded) => (
        <div>
          <div className={`font-bold ${isAnyExpanded ? 'text-2xl mb-1' : 'text-6xl mb-3'}`}>
            ${financials?.total_revenue?.toLocaleString() ?? '0'}
          </div>
          {forecast && (
            <div className={`font-bold flex items-center justify-center gap-1 ${isAnyExpanded ? 'text-sm' : 'text-base'} ${forecast.mom_growth_percent >= 0 ? 'text-green-400' : 'text-red-400'}`}>
              {forecast.mom_growth_percent >= 0 ? '↑' : '↓'} {Math.abs(forecast.mom_growth_percent)}% MoM Growth
            </div>
          )}
        </div>
      ),
      expandedContent: <RevenueTrendChart data={revenueSeries} forecast={forecast} />,
    },
    {
      id: 'target',
      title: 'Revenue vs Target',
      expandable: !!target,
      compactContent: (isAnyExpanded) => target
        ? <RevenueVsTargetGauge {...target} large={!isAnyExpanded} />
        : <div className="text-gray-400 text-sm py-6">Not enough data</div>,
      expandedContent: target ? <RevenueVsTargetGauge {...target} expanded onChangeTarget={updateTarget} /> : undefined,
    },
    {
      id: 'average_check',
      title: 'Average Check',
      expandable: false,
      compactContent: (isAnyExpanded) => (
        <div>
          <div className={`font-bold text-zinc-900 ${isAnyExpanded ? 'text-2xl mb-1' : 'text-6xl mb-3'}`}>
            ${financials?.average_check?.toLocaleString() ?? '0'}
          </div>
          <div className={`text-gray-500 font-medium ${isAnyExpanded ? 'text-xs' : 'text-sm'}`}>
            Based on {financials?.total_completed_orders ?? 0} completed orders
          </div>
        </div>
      ),
    },
    {
      id: 'ttfo',
      title: 'Time-to-First-Order',
      expandable: false,
      compactContent: (isAnyExpanded) => (
        <div>
          <div className={`font-bold text-zinc-900 ${isAnyExpanded ? 'text-2xl mb-1' : 'text-6xl mb-3'}`}>
            {cohort?.average_days_to_first_order ?? '0'} <span className={`text-gray-400 ${isAnyExpanded ? 'text-sm' : 'text-2xl'}`}>days</span>
          </div>
          <div className={`text-gray-500 font-medium ${isAnyExpanded ? 'text-xs' : 'text-sm'}`}>
            Cohort size: {cohort?.analyzed_users ?? 0} users
          </div>
        </div>
      ),
    },
  ];

  return (
    <div className="max-w-7xl mx-auto p-6 bg-white rounded-xl shadow-lg border border-gray-100">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-zinc-900 mb-2">Business Analytics</h1>
        <p className="text-gray-500">Live metrics with interactive, real-time charts. Click a card to expand it.</p>
      </div>

      <BentoGrid cards={cards} expandedId={expandedId} onCardClick={handleCardClick} />
    </div>
  );
};
