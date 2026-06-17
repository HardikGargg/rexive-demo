import React from 'react';
import { useNavigate } from 'react-router-dom';
import type { DiscoverItem } from '../../types';
import { getMatchReason } from '../../types';
import { MatchChip, MatchGauge } from './MatchGauge';
import { CategoryBadge } from '../fellowships/FellowshipsBrowse';

// ─── Individual Discover card ──────────────────────────────────────────────────
export const DiscoverCard: React.FC<{ item: DiscoverItem; compact?: boolean }> = ({
  item,
  compact = false,
}) => {
  const navigate = useNavigate();
  const isVenue  = item.item_type.startsWith('venue_');
  const now      = Date.now();
  const daysUntil = item.deadline
    ? Math.ceil((new Date(item.deadline).getTime() - now) / 86400000)
    : null;

  const reason = getMatchReason(item);

  const handleClick = () => {
    if (isVenue) navigate(`/venues/${item.item_id}`);
    else navigate(`/fellowships/${item.item_id}`);
  };

  return (
    <div
      id={`discover-card-${item.item_id}`}
      onClick={handleClick}
      className={`group bg-white border border-[#c6c6cd] rounded-xl cursor-pointer
        hover:shadow-md hover:border-[#006a61]/60
        transition-all duration-200 flex flex-col gap-3
        ${compact ? 'p-4 min-w-[240px] max-w-[300px]' : 'p-5 min-w-[260px] max-w-[330px]'}
      `}
    >
      {/* Header badges */}
      <div className="flex items-center gap-1.5 flex-wrap">
        {isVenue ? (
          <span className={`text-[9px] px-1.5 py-0.5 rounded font-bold uppercase tracking-widest border ${
            item.item_type === 'venue_conference'
              ? 'border-[#d3e4fe] text-[#006a61] bg-[#e5eeff]'
              : 'border-sky-200 text-sky-600 bg-sky-50'
          }`}>
            {item.item_type === 'venue_conference' ? 'Conference' : 'Journal'}
          </span>
        ) : (
          <CategoryBadge category={(item.meta?.category as string) ?? item.subtitle} />
        )}
        {(() => {
          const tier = item.meta?.tier as string | undefined;
          if (!isVenue || !tier || tier === 'N/A') return null;
          return (
            <span className="text-[9px] font-bold px-1.5 py-0.5 rounded border border-amber-200 text-amber-600 bg-amber-50 uppercase tracking-widest">
              {tier}
            </span>
          );
        })()}
        <MatchChip similarity={item.similarity} />
      </div>

      {/* Title + subtitle */}
      <div className="flex-1 min-w-0">
        <h3 className={`font-serif font-bold text-[#0b1c30] tracking-tight leading-tight group-hover:text-[#006a61] transition-colors line-clamp-2 ${compact ? 'text-sm' : 'text-[15px]'}`}>
          {item.title}
        </h3>
        {!compact && (
          <p className="text-[11px] text-slate-500 mt-0.5 line-clamp-1">{item.subtitle}</p>
        )}
      </div>

      {/* Match gauge bar */}
      {item.similarity > 0 && (
        <MatchGauge similarity={item.similarity} showPercent={false} />
      )}

      {/* "Why matched" reason */}
      {reason && (
        <p className="text-[10px] text-slate-400 font-medium truncate">
          {isVenue ? '🏛' : '🎓'} {reason}
        </p>
      )}

      {/* Deadline pill */}
      {daysUntil !== null && (
        <div className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-[10px] font-semibold ${
          daysUntil < 0  ? 'bg-slate-50 text-slate-400 border border-slate-100' :
          daysUntil < 14 ? 'bg-rose-50 text-rose-600 border border-rose-100' :
                           'bg-[#e5eeff] text-[#006a61] border border-[#d3e4fe]'
        }`}>
          <span>{daysUntil < 0 ? '⏳' : daysUntil < 14 ? '🔥' : '📅'}</span>
          <span>
            {daysUntil < 0 ? 'Closed'
              : daysUntil < 14 ? `${daysUntil}d left`
              : `${daysUntil} days`}
          </span>
        </div>
      )}
    </div>
  );
};

// ─── Skeleton card ────────────────────────────────────────────────────────────
export const DiscoverCardSkeleton: React.FC<{ compact?: boolean }> = ({ compact }) => (
  <div className={`bg-slate-100 border border-slate-200/60 rounded-xl animate-pulse flex-shrink-0
    ${compact ? 'h-28 w-60' : 'h-40 w-72'}
  `} />
);

// ─── Scrollable recommendation section ────────────────────────────────────────
interface RecommendedSectionProps {
  title: string;
  emoji: string;
  items: DiscoverItem[];
  loading: boolean;
  compact?: boolean;
  skeletonCount?: number;
}

export const RecommendedSection: React.FC<RecommendedSectionProps> = ({
  title,
  emoji,
  items,
  loading,
  compact = false,
  skeletonCount = 3,
}) => {
  if (!loading && items.length === 0) return null;

  return (
    <section className="space-y-4">
      <div className="flex items-center gap-2">
        <span className="text-base">{emoji}</span>
        <h3 className="text-xl font-serif font-semibold text-[#0b1c30]">
          {title}
        </h3>
        {!loading && items.length > 0 && (
          <span className="text-[10px] font-semibold text-slate-400 bg-white border border-[#c6c6cd] px-2 py-0.5 rounded-full">
            {items.length}
          </span>
        )}
      </div>

      <div className="flex gap-3 overflow-x-auto pb-3 scroll-smooth [&::-webkit-scrollbar]:hidden [-ms-overflow-style:none] [scrollbar-width:none]">
        {loading
          ? Array.from({ length: skeletonCount }).map((_, i) => (
              <div key={i} className="flex-shrink-0">
                <DiscoverCardSkeleton compact={compact} />
              </div>
            ))
          : items.map(item => (
              <div key={`${item.item_type}:${item.item_id}`} className="flex-shrink-0">
                <DiscoverCard item={item} compact={compact} />
              </div>
            ))}
      </div>
    </section>
  );
};

export default RecommendedSection;
