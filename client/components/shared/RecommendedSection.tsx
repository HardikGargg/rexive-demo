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
      className={`group bg-white dark:bg-neutral-900 border border-slate-100 dark:border-neutral-800 rounded-2xl cursor-pointer
        hover:shadow-lg hover:border-violet-200 dark:hover:border-violet-800
        transition-all duration-200 flex flex-col gap-3
        ${compact ? 'p-4 min-w-[240px] max-w-[300px]' : 'p-5 min-w-[260px] max-w-[330px]'}
      `}
    >
      {/* Header badges */}
      <div className="flex items-center gap-1.5 flex-wrap">
        {isVenue ? (
          <span className={`text-[9px] px-1.5 py-0.5 rounded font-black uppercase tracking-widest border ${
            item.item_type === 'venue_conference'
              ? 'border-violet-200 text-violet-600 dark:text-violet-400 bg-violet-50 dark:bg-violet-900/20 dark:border-violet-800'
              : 'border-sky-200 text-sky-600 dark:text-sky-400 bg-sky-50 dark:bg-sky-900/20 dark:border-sky-800'
          }`}>
            {item.item_type === 'venue_conference' ? 'Conference' : 'Journal'}
          </span>
        ) : (
          <CategoryBadge category={(item.meta?.category as string) ?? item.subtitle} />
        )}
        {/* Tier badge for venues */}
        {(() => {
          const tier = item.meta?.tier as string | undefined;
          if (!isVenue || !tier || tier === 'N/A') return null;
          return (
            <span className="text-[9px] font-black px-1.5 py-0.5 rounded border border-amber-200 text-amber-600 dark:text-amber-400 bg-amber-50 dark:bg-amber-900/20 uppercase tracking-widest">
              {tier}
            </span>
          );
        })()}
        <MatchChip similarity={item.similarity} />
      </div>

      {/* Title + subtitle */}
      <div className="flex-1 min-w-0">
        <h3 className={`font-black text-black dark:text-white tracking-tight leading-tight group-hover:text-violet-600 dark:group-hover:text-violet-400 transition-colors line-clamp-2 ${compact ? 'text-sm' : 'text-[15px]'}`}>
          {item.title}
        </h3>
        {!compact && (
          <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5 line-clamp-1">{item.subtitle}</p>
        )}
      </div>

      {/* Match gauge bar */}
      {item.similarity > 0 && (
        <MatchGauge similarity={item.similarity} showPercent={false} />
      )}

      {/* "Why matched" reason */}
      {reason && (
        <p className="text-[10px] text-slate-400 dark:text-slate-500 font-medium truncate">
          {isVenue ? '🏛' : '🎓'} {reason}
        </p>
      )}

      {/* Deadline pill */}
      {daysUntil !== null && (
        <div className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-[10px] font-semibold ${
          daysUntil < 0     ? 'bg-slate-50 dark:bg-neutral-800 text-slate-400' :
          daysUntil < 14    ? 'bg-red-50 dark:bg-red-900/20 text-red-600 dark:text-red-400' :
                              'bg-emerald-50 dark:bg-emerald-900/20 text-emerald-700 dark:text-emerald-400'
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
  <div className={`bg-slate-100 dark:bg-neutral-900 rounded-2xl animate-pulse flex-shrink-0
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
    <div>
      <div className="flex items-center gap-2 mb-3">
        <span className="text-base">{emoji}</span>
        <h3 className="text-[11px] font-black uppercase tracking-widest text-slate-400">
          {title}
        </h3>
        {!loading && items.length > 0 && (
          <span className="text-[10px] text-slate-300 dark:text-slate-600 font-semibold">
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
    </div>
  );
};

export default RecommendedSection;
