import { useState } from 'react';
import { RadialBarChart, RadialBar, PolarAngleAxis, ResponsiveContainer } from 'recharts';
import type { RevenueVsTarget } from '../../hooks/useAnalyticsData';

const STATUS_COLORS: Record<RevenueVsTarget['status'], string> = {
  on_track: '#22c55e',
  at_risk: '#eab308',
  off_track: '#ef4444',
};

const STATUS_LABELS: Record<RevenueVsTarget['status'], string> = {
  on_track: 'On Track',
  at_risk: 'At Risk',
  off_track: 'Off Track',
};

interface Props extends RevenueVsTarget {
  expanded?: boolean;
  large?: boolean;
  onChangeTarget?: (newTarget: number) => Promise<boolean>;
}

export const RevenueVsTargetGauge = ({ target, actual, percent_of_target, status, expanded, large, onChangeTarget }: Props) => {
  const color = STATUS_COLORS[status];
  const gaugeData = [{ value: Math.min(percent_of_target, 100) }];
  const big = expanded || large;

  const [isEditing, setIsEditing] = useState(false);
  const [inputValue, setInputValue] = useState(String(target));
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const startEditing = () => {
    setInputValue(String(target));
    setFormError(null);
    setIsEditing(true);
  };

  const handleSave = async () => {
    const parsed = Number(inputValue);
    if (inputValue.trim() === '' || Number.isNaN(parsed)) {
      setFormError('Enter a valid number');
      return;
    }
    if (parsed <= 0) {
      setFormError('Target must be greater than 0');
      return;
    }
    setFormError(null);
    setSaving(true);
    try {
      const ok = await onChangeTarget?.(parsed);
      if (ok) {
        setIsEditing(false);
      } else {
        setFormError('Failed to save — please try again');
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="flex flex-col items-center h-full w-full">
      {/* flex-1 — the gauge fills all space the card gives it, not fixed
          pixels; cy="85%" (not 100%) leaves room below the arc so the text
          underneath doesn't overlap the bar's rounded caps. min-h in "large"
          mode gives ResponsiveContainer more height to compute the radius
          from — for a semicircle, arc width ≈ 2×radius, so more height
          means a wider arc. */}
      <div className="flex-1 w-full min-h-0">
        <ResponsiveContainer width="100%" height="100%">
          <RadialBarChart
            cx="50%"
            cy="85%"
            innerRadius={big ? '78%' : '70%'}
            outerRadius="100%"
            barSize={large ? 30 : expanded ? 22 : 18}
            data={gaugeData}
            startAngle={180}
            endAngle={0}
          >
            <PolarAngleAxis type="number" domain={[0, 100]} angleAxisId={0} tick={false} />
            <RadialBar background={{ fill: '#3f3f46' }} dataKey="value" fill={color} cornerRadius={10} />
          </RadialBarChart>
        </ResponsiveContainer>
      </div>

      <div className="text-center shrink-0 pb-1">
        <div className={`font-bold ${large ? 'text-4xl' : expanded ? 'text-4xl' : 'text-2xl'}`} style={{ color }}>{percent_of_target}%</div>
        <div className={`text-gray-400 ${large ? 'text-sm' : 'text-xs'}`}>${actual.toLocaleString()} / ${target.toLocaleString()}</div>
        <div className={`uppercase tracking-wider font-bold mt-1 ${large ? 'text-xs' : 'text-[10px]'}`} style={{ color }}>{STATUS_LABELS[status]}</div>
      </div>

      {expanded && (
        <div className="w-full max-w-xs mt-6 px-2 shrink-0">
          <div className="text-xs uppercase tracking-wider text-gray-400 mb-2">Bullet Breakdown</div>
          <div className="relative h-5 w-full rounded-full overflow-hidden flex">
            <div className="h-full bg-red-950" style={{ width: '40%' }} />
            <div className="h-full bg-yellow-900" style={{ width: '30%' }} />
            <div className="h-full bg-green-950" style={{ width: '30%' }} />
          </div>
          <div
            className="relative -mt-5 h-5 rounded-full transition-all duration-700"
            style={{ width: `${Math.min(percent_of_target, 100)}%`, backgroundColor: color }}
          />
          <div className="flex justify-between text-[10px] text-gray-500 mt-1">
            <span>0%</span>
            <span>Target (100%)</span>
          </div>

          {onChangeTarget && (
            <div className="mt-6" onClick={(e) => e.stopPropagation()}>
              {isEditing ? (
                <div>
                  <div className="flex items-center gap-2">
                    <input
                      type="number"
                      min={1}
                      value={inputValue}
                      onChange={(e) => { setInputValue(e.target.value); setFormError(null); }}
                      className={`flex-1 p-2 text-sm bg-white border rounded-md text-zinc-900 outline-none focus:ring-2 ${
                        formError ? 'border-red-500 focus:ring-red-500' : 'border-gray-300 focus:ring-red-500'
                      }`}
                      autoFocus
                    />
                    <button
                      onClick={handleSave}
                      disabled={saving}
                      className="bg-red-600 hover:bg-red-700 text-white text-sm font-bold px-3 py-2 rounded-md disabled:bg-gray-400"
                    >
                      {saving ? 'Saving...' : 'Save'}
                    </button>
                    <button
                      onClick={() => { setIsEditing(false); setFormError(null); }}
                      disabled={saving}
                      className="bg-gray-200 hover:bg-gray-300 text-gray-800 text-sm font-bold px-3 py-2 rounded-md"
                    >
                      Cancel
                    </button>
                  </div>
                  {formError && <div className="text-xs text-red-500 font-medium mt-1.5 text-left">{formError}</div>}
                </div>
              ) : (
                <button
                  onClick={startEditing}
                  className="w-full text-sm font-bold px-3 py-2 rounded-md bg-zinc-900 hover:bg-zinc-800 text-white border border-zinc-800 transition-colors"
                >
                  Change Target
                </button>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
