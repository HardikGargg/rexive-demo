import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { fetchFollowedFellowships, toggleFollowFellowship } from '../../services/fellowshipService';
import type { Fellowship } from '../../types';

interface GrantsArchiveSectionProps {
  dbUserId: number | null;
}

const CountdownBadge: React.FC<{ deadline: string | null; rolling: boolean }> = ({ deadline, rolling }) => {
  const [display, setDisplay] = useState('');

  useEffect(() => {
    if (rolling) { setDisplay('Rolling'); return; }
    if (!deadline) return;
    const update = () => {
      const diff = new Date(deadline).getTime() - Date.now();
      if (diff <= 0) { setDisplay('Closed'); return; }
      const d = Math.floor(diff / 86400000);
      if (d > 30) { setDisplay(`${Math.floor(d / 30)}mo`); return; }
      if (d > 0)  { setDisplay(`${d}d`); return; }
      const h = Math.floor((diff % 86400000) / 3600000);
      setDisplay(`${h}h`);
    };
    update();
    const t = setInterval(update, 60000);
    return () => clearInterval(t);
  }, [deadline, rolling]);

  if (!display) return null;

  const isRolling = display === 'Rolling';
  const urgent = !isRolling && display !== 'Closed' && parseInt(display) < 14;

  return (
    <span className={`text-[9px] font-black px-1.5 py-0.5 rounded tabular-nums ${
      display === 'Closed'
        ? 'bg-slate-100 dark:bg-neutral-800 text-slate-400'
        : isRolling
          ? 'bg-sky-100 dark:bg-sky-900/40 text-sky-600 dark:text-sky-400'
          : urgent
            ? 'bg-red-500 text-white animate-pulse'
            : 'bg-emerald-100 dark:bg-emerald-900/40 text-emerald-700 dark:text-emerald-400'
    }`}>
      {display === 'Closed' ? '—' : isRolling ? '📖' : `⏱ ${display}`}
    </span>
  );
};

const GrantRow: React.FC<{
  grant: Fellowship;
  onGrantClick: (id: string) => void;
  onUnfollow: (id: string) => void;
}> = ({ grant, onGrantClick, onUnfollow }) => {
  const [hovered, setHovered] = useState(false);

  return (
    <div
      className="group/row flex items-center justify-between gap-2 px-2 py-1.5 rounded-lg cursor-pointer hover:bg-white/5 transition-colors"
      onClick={() => onGrantClick(grant.id)}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <div className="flex items-center gap-2 min-w-0">
        <span className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${
          grant.category === 'Fellowship' ? 'bg-violet-500'
          : grant.category === 'Grant' ? 'bg-emerald-500'
          : grant.category === 'Travel Grant' ? 'bg-sky-500'
          : grant.category === 'Award' ? 'bg-amber-500'
          : 'bg-pink-500'
        }`} />
        <span className="text-[12px] font-bold text-slate-200 truncate">{grant.name}</span>
      </div>
      <div className="flex items-center gap-1 flex-shrink-0">
        {hovered ? (
          <button
            onClick={e => { e.stopPropagation(); onUnfollow(grant.id); }}
            className="text-[9px] font-black text-red-400 hover:text-red-600 px-1.5 py-0.5 rounded hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors uppercase"
          >
            Unfollow
          </button>
        ) : (
          <CountdownBadge deadline={grant.deadline} rolling={grant.rolling_deadline} />
        )}
      </div>
    </div>
  );
};

const GrantsArchiveSection: React.FC<GrantsArchiveSectionProps> = ({ dbUserId }) => {
  const navigate = useNavigate();
  const [isOpen, setIsOpen] = useState(true);
  const [grants, setGrants] = useState<Fellowship[]>([]);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    if (!dbUserId) return;
    setLoading(true);
    try {
      const data = await fetchFollowedFellowships(dbUserId);
      setGrants(data);
    } catch (e) {
      console.error('Grants archive load error:', e);
    } finally {
      setLoading(false);
    }
  }, [dbUserId]);

  useEffect(() => { load(); }, [load]);

  const handleUnfollow = async (grantId: string) => {
    if (!dbUserId) return;
    try {
      await toggleFollowFellowship(grantId, dbUserId);
      setGrants(prev => prev.filter(g => g.id !== grantId));
    } catch (e) {
      console.error('Unfollow failed:', e);
    }
  };

  const displayGrants = grants.slice(0, 3);

  if (!dbUserId) return null;

  return (
    <div className="mt-2">
      <button
        onClick={() => setIsOpen(p => !p)}
        className="flex items-center justify-between w-full px-4 py-1.5 group"
      >
        <span className="text-[10px] font-bold text-slate-300 dark:text-slate-700 uppercase tracking-[0.2em]">
          Followed Grants
        </span>
        <div className="flex items-center gap-1">
          {grants.length > 0 && (
            <span className="text-[9px] font-black bg-slate-100 dark:bg-neutral-800 text-slate-500 dark:text-slate-400 px-1.5 py-0.5 rounded-full">
              {grants.length}
            </span>
          )}
          <svg
            className={`w-3 h-3 text-slate-300 dark:text-slate-700 transition-transform duration-200 ${isOpen ? 'rotate-0' : '-rotate-90'}`}
            fill="none" viewBox="0 0 24 24" stroke="currentColor"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M19 9l-7 7-7-7" />
          </svg>
        </div>
      </button>

      <div className={`overflow-hidden transition-all duration-300 ease-in-out ${isOpen ? 'max-h-96 opacity-100' : 'max-h-0 opacity-0'}`}>
        {loading ? (
          <div className="flex justify-center py-3">
            <div className="w-4 h-4 border-2 border-slate-200 dark:border-neutral-700 border-t-emerald-500 rounded-full animate-spin" />
          </div>
        ) : grants.length === 0 ? (
          <p className="px-4 text-[11px] text-slate-400 dark:text-slate-600 py-2 italic">No grants followed yet.</p>
        ) : (
          <div className="px-2 space-y-0.5 pb-2">
            {displayGrants.map(g => (
              <GrantRow
                key={g.id}
                grant={g}
                onGrantClick={(id) => navigate(`/fellowships/${id}`)}
                onUnfollow={handleUnfollow}
              />
            ))}
            {grants.length > 3 && (
              <div className="px-2 pt-2">
                <Link
                  to="/followed-grants"
                  className="block text-center text-[10px] font-bold text-emerald-500 hover:text-emerald-700 bg-emerald-50 dark:bg-emerald-900/20 py-1.5 rounded-lg uppercase tracking-widest transition-colors"
                >
                  View All ({grants.length})
                </Link>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default GrantsArchiveSection;
