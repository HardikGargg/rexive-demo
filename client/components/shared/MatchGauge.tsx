import React from 'react';
import type { MatchTier } from '../../types';
import { getMatchTier } from '../../types';

interface MatchGaugeProps {
  similarity: number;
  showPercent?: boolean;
  className?: string;
}

const TIER_CONFIG: Record<MatchTier, { bar: string; glow: string; text: string; label: string }> = {
  excellent: {
    bar:   'bg-gradient-to-r from-violet-500 to-purple-500',
    glow:  'shadow-violet-400/50',
    text:  'text-violet-600 dark:text-violet-400',
    label: 'Excellent',
  },
  good: {
    bar:   'bg-gradient-to-r from-blue-500 to-cyan-500',
    glow:  'shadow-blue-400/30',
    text:  'text-blue-600 dark:text-blue-400',
    label: 'Good',
  },
  moderate: {
    bar:   'bg-gradient-to-r from-slate-400 to-slate-500',
    glow:  '',
    text:  'text-slate-500 dark:text-slate-400',
    label: 'Moderate',
  },
};

export const MatchGauge: React.FC<MatchGaugeProps> = ({
  similarity,
  showPercent = true,
  className = '',
}) => {
  const tier   = getMatchTier(similarity);
  const config = TIER_CONFIG[tier];
  const pct    = Math.round(similarity * 100);
  const width  = Math.max(4, pct); // min 4% so bar is always visible

  return (
    <div className={`flex items-center gap-2 ${className}`}>
      {/* Bar track */}
      <div className="flex-1 h-1 bg-slate-100 dark:bg-neutral-700 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${config.bar} ${config.glow ? `shadow-sm ${config.glow}` : ''}`}
          style={{ width: `${width}%` }}
        />
      </div>
      {/* Percent label */}
      {showPercent && (
        <span className={`text-[9px] font-black tabular-nums ${config.text}`}>
          {pct}%
        </span>
      )}
    </div>
  );
};

/** Compact pill chip used inside cards. */
export const MatchChip: React.FC<{ similarity: number }> = ({ similarity }) => {
  const tier   = getMatchTier(similarity);
  const pct    = Math.round(similarity * 100);
  const styles: Record<MatchTier, string> = {
    excellent: 'bg-violet-50 dark:bg-violet-900/30 border-violet-200 dark:border-violet-700 text-violet-600 dark:text-violet-300',
    good:      'bg-blue-50 dark:bg-blue-900/20 border-blue-200 dark:border-blue-800 text-blue-600 dark:text-blue-400',
    moderate:  'bg-slate-50 dark:bg-neutral-800 border-slate-200 dark:border-neutral-700 text-slate-500 dark:text-slate-400',
  };

  return (
    <span className={`inline-flex items-center gap-1 text-[9px] px-1.5 py-0.5 rounded border font-black uppercase tracking-widest ${styles[tier]}`}>
      {tier === 'excellent' && (
        <span className="w-1.5 h-1.5 rounded-full bg-violet-500 animate-pulse" />
      )}
      {pct}% match
    </span>
  );
};

export default MatchGauge;
