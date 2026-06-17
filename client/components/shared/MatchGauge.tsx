import React from 'react';
import type { MatchTier } from '../../types';
import { getMatchTier } from '../../types';

interface MatchGaugeProps {
  similarity: number;
  showPercent?: boolean;
  className?: string;
}

const TIER_CONFIG: Record<MatchTier, { bar: string; text: string }> = {
  excellent: {
    bar:  'bg-gradient-to-r from-[#006a61] to-teal-400',
    text: 'text-[#006a61]',
  },
  good: {
    bar:  'bg-gradient-to-r from-sky-500 to-cyan-400',
    text: 'text-sky-600',
  },
  moderate: {
    bar:  'bg-gradient-to-r from-slate-300 to-slate-400',
    text: 'text-slate-500',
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
  const width  = Math.max(4, pct);

  return (
    <div className={`flex items-center gap-2 ${className}`}>
      <div className="flex-1 h-1 bg-slate-100 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${config.bar}`}
          style={{ width: `${width}%` }}
        />
      </div>
      {showPercent && (
        <span className={`text-[9px] font-bold uppercase tracking-widest ${config.text}`}>
          {tier}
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
    excellent: 'bg-[#e5eeff] border-[#d3e4fe] text-[#006a61]',
    good:      'bg-sky-50 border-sky-200 text-sky-600',
    moderate:  'bg-slate-50 border-slate-200 text-slate-500',
  };

  return (
    <span className={`inline-flex items-center gap-1 text-[9px] px-1.5 py-0.5 rounded border font-bold uppercase tracking-widest ${styles[tier]}`}>
      {tier === 'excellent' && (
        <span className="w-1.5 h-1.5 rounded-full bg-[#006a61] animate-pulse" />
      )}
      {tier} match
    </span>
  );
};

export default MatchGauge;
