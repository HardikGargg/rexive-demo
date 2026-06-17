import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { fetchFollowedFellowships, toggleFollowFellowship, countryFlag } from '../../services/fellowshipService';
import type { Fellowship, FellowshipCategory } from '../../types';

const CATEGORY_COLORS: Record<FellowshipCategory, { dot: string; badge: string }> = {
  Fellowship:    { dot: 'bg-violet-500',  badge: 'border-violet-200 text-violet-600 bg-violet-50' },
  Grant:         { dot: 'bg-emerald-500', badge: 'border-emerald-200 text-emerald-600 bg-emerald-50' },
  'Travel Grant':{ dot: 'bg-sky-500',     badge: 'border-sky-200 text-sky-600 bg-sky-50' },
  Award:         { dot: 'bg-amber-500',   badge: 'border-amber-200 text-amber-600 bg-amber-50' },
  Scholarship:   { dot: 'bg-pink-500',    badge: 'border-pink-200 text-pink-600 bg-pink-50' },
};

const FollowedGrantsPage: React.FC<{ dbUserId: number | null }> = ({ dbUserId }) => {
  const navigate = useNavigate();
  const [grants, setGrants] = useState<Fellowship[]>([]);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    if (!dbUserId) return;
    setLoading(true);
    try {
      const data = await fetchFollowedFellowships(dbUserId);
      setGrants(data);
    } catch (e) {
      console.error('Followed grants load error:', e);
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

  // Group by category
  const grouped = grants.reduce<Record<string, Fellowship[]>>((acc, g) => {
    const cat = g.category || 'Other';
    if (!acc[cat]) acc[cat] = [];
    acc[cat].push(g);
    return acc;
  }, {});

  if (!dbUserId) return null;

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-serif font-bold text-[#0b1c30]">Followed Grants</h1>
        <button onClick={() => navigate(-1)} className="text-sm font-semibold text-slate-500 hover:text-slate-800">
          ← Back
        </button>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {[1,2,3,4,5,6].map(i => <div key={i} className="h-36 bg-slate-100 rounded-xl animate-pulse" />)}
        </div>
      ) : grants.length === 0 ? (
        <div className="text-center py-16 bg-white border border-dashed border-slate-300 rounded-2xl">
          <p className="text-slate-500 font-semibold mb-2">You aren't following any grants yet.</p>
          <button onClick={() => navigate('/fellowships')} className="text-[#006a61] font-bold hover:underline">
            Browse Fellowships & Grants
          </button>
        </div>
      ) : (
        <div className="space-y-8">
          {Object.entries(grouped).map(([category, items]) => (
            <div key={category} className="space-y-4">
              <h2 className="text-sm font-bold text-slate-500 uppercase tracking-widest border-b border-slate-200 pb-2">
                {category} ({items.length})
              </h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {items.map(g => (
                  <GrantCard
                    key={g.id}
                    grant={g}
                    onUnfollow={() => handleUnfollow(g.id)}
                    onClick={() => navigate(`/fellowships/${g.id}`)}
                  />
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

const GrantCard: React.FC<{ grant: Fellowship; onUnfollow: () => void; onClick: () => void }> = ({ grant, onUnfollow, onClick }) => {
  const colors = CATEGORY_COLORS[grant.category] ?? { dot: 'bg-slate-400', badge: 'border-slate-200 text-slate-500 bg-slate-50' };

  const daysLeft = !grant.deadline || grant.rolling_deadline
    ? null
    : Math.ceil((new Date(grant.deadline).getTime() - Date.now()) / 86400000);

  return (
    <div
      onClick={onClick}
      className="bg-white border border-[#c6c6cd] rounded-xl p-4 cursor-pointer hover:border-[#006a61] hover:shadow-md transition-all flex flex-col gap-3 relative group"
    >
      <div className="flex items-start justify-between gap-2">
        <h3 className="font-serif font-bold text-[#0b1c30] group-hover:text-[#006a61] transition-colors line-clamp-2 text-sm leading-snug pr-1">
          {grant.name}
        </h3>
        <span className={`flex-shrink-0 text-[10px] font-bold px-1.5 py-0.5 rounded border uppercase tracking-widest ${colors.badge}`}>
          {grant.category}
        </span>
      </div>

      <div className="flex items-center gap-2 text-[11px] text-slate-400">
        <span>{countryFlag(grant.country)}</span>
        <span className="truncate">{grant.funder}</span>
      </div>

      {grant.amount && (
        <span className="text-[10px] font-bold text-emerald-600 bg-emerald-50 border border-emerald-100 px-2 py-0.5 rounded w-fit">
          {grant.amount}
        </span>
      )}

      <div className="flex items-center justify-between mt-auto pt-2 border-t border-slate-100">
        <span className={`text-[10px] font-semibold ${
          grant.rolling_deadline
            ? 'text-sky-500'
            : daysLeft === null
              ? 'text-slate-400'
              : daysLeft < 0
                ? 'text-slate-400'
                : daysLeft < 21
                  ? 'text-red-500'
                  : 'text-emerald-600'
        }`}>
          {grant.rolling_deadline
            ? 'Rolling deadline'
            : grant.deadline
              ? daysLeft !== null && daysLeft < 0
                ? 'Deadline passed'
                : daysLeft === 0
                  ? 'Due today!'
                  : daysLeft !== null
                    ? `${daysLeft}d left`
                    : new Date(grant.deadline).toLocaleDateString()
              : 'No deadline'}
        </span>
        <button
          onClick={e => { e.stopPropagation(); onUnfollow(); }}
          className="text-[10px] font-bold text-slate-400 hover:text-red-500 uppercase tracking-widest transition-colors"
        >
          Unfollow
        </button>
      </div>
    </div>
  );
};

export default FollowedGrantsPage;
