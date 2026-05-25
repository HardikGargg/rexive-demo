import React, { useState, useEffect } from 'react';
import { fetchFellowshipDetail, toggleFollowFellowship, countryFlag } from '../../services/fellowshipService';
import type { Fellowship } from '../../types';
import { CategoryBadge } from './FellowshipsBrowse';

interface FellowshipDetailProps {
  fellowshipId: string;
  dbUserId: number | null;
  onBack: () => void;
}

const FellowshipDetail: React.FC<FellowshipDetailProps> = ({ fellowshipId, dbUserId, onBack }) => {
  const [fellowship,    setFellowship]    = useState<Fellowship | null>(null);
  const [loading,       setLoading]       = useState(true);
  const [following,     setFollowing]     = useState(false);
  const [followLoading, setFollowLoading] = useState(false);
  const [followError,   setFollowError]   = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    fetchFellowshipDetail(fellowshipId)
      .then(data => { setFellowship(data); setFollowing(!!data.is_following); })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [fellowshipId]);

  const handleFollow = async () => {
    if (!fellowship) return;
    if (!dbUserId) { setFollowError('Log in to follow'); setTimeout(() => setFollowError(null), 3000); return; }
    setFollowLoading(true);
    try {
      const res = await toggleFollowFellowship(fellowship.id, dbUserId);
      setFollowing(res.action === 'followed');
    } catch { setFollowError('Failed — try again'); setTimeout(() => setFollowError(null), 4000); }
    finally { setFollowLoading(false); }
  };

  if (loading) return (
    <div className="flex flex-col items-center justify-center py-24 gap-4">
      <div className="w-8 h-8 border-2 border-slate-200 dark:border-neutral-700 border-t-violet-500 rounded-full animate-spin" />
      <p className="text-xs text-slate-400 uppercase tracking-widest">Loading</p>
    </div>
  );

  if (!fellowship) return (
    <div className="text-center py-16">
      <p className="text-slate-500">Fellowship not found.</p>
      <button onClick={onBack} className="mt-4 text-sm underline text-slate-400">← Back</button>
    </div>
  );

  const now = Date.now();
  const daysUntil = fellowship.rolling_deadline || !fellowship.deadline
    ? null
    : Math.ceil((new Date(fellowship.deadline).getTime() - now) / 86400000);

  return (
    <div className="space-y-6 pb-12">
      {/* Hero */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-slate-900 via-violet-950 to-slate-900 p-8 text-white shadow-lg">
        <div className="absolute inset-0 pointer-events-none overflow-hidden">
          <div className="absolute -top-12 -right-12 w-48 h-48 bg-violet-500/20 rounded-full blur-3xl" />
          <div className="absolute -bottom-8 -left-8 w-32 h-32 bg-indigo-500/20 rounded-full blur-2xl" />
        </div>
        <div className="relative z-10">
          <div className="flex items-center gap-3 mb-4">
            <button onClick={onBack} className="text-white/50 hover:text-white transition-colors text-xs flex items-center gap-1">
              <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M15 19l-7-7 7-7" /></svg>
              Fellowships
            </button>
            <span className="text-white/30">/</span>
            <CategoryBadge category={fellowship.category} />
          </div>
          <div className="flex items-start justify-between gap-4">
            <div>
              <h1 className="text-3xl font-black tracking-tight text-white leading-tight mb-1">{fellowship.name}</h1>
              <p className="text-white/60 text-sm">{fellowship.funder}</p>
              <p className="text-white/40 text-sm mt-0.5">{countryFlag(fellowship.country)} {fellowship.country}</p>
            </div>
            <div className="flex flex-col items-end gap-2 flex-shrink-0">
              {fellowship.amount && (
                <span className="text-[11px] font-black px-3 py-1.5 rounded-lg border border-emerald-400/40 text-emerald-300 bg-emerald-500/10 uppercase tracking-wide whitespace-nowrap">
                  {fellowship.amount}
                </span>
              )}
              <button onClick={handleFollow} disabled={followLoading}
                className={`px-5 py-2.5 rounded-xl text-[11px] font-black uppercase tracking-widest transition-all border ${
                  following ? 'bg-white/10 border-white/20 text-white hover:bg-red-500/20 hover:border-red-400/40' : 'bg-white text-black border-white hover:bg-white/90'
                } disabled:opacity-60`}>
                {followLoading ? <span className="flex items-center gap-1.5"><span className="w-3 h-3 border-2 border-current border-t-transparent rounded-full animate-spin" />…</span> : following ? '✓ Following' : '+ Follow'}
              </button>
              {followError && <p className="text-[10px] text-red-300 font-semibold">⚠ {followError}</p>}
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Main content */}
        <div className="md:col-span-2 space-y-4">
          {fellowship.description && (
            <div className="bg-white dark:bg-neutral-900 rounded-2xl border border-slate-100 dark:border-neutral-800 p-6">
              <p className="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-3">About</p>
              <p className="text-sm text-slate-700 dark:text-slate-300 leading-relaxed">{fellowship.description}</p>
            </div>
          )}

          {/* Apply CTA */}
          {fellowship.apply_url && (
            <a href={fellowship.apply_url.startsWith('mailto:') ? fellowship.apply_url : fellowship.apply_url}
              target={fellowship.apply_url.startsWith('mailto:') ? undefined : '_blank'}
              rel="noopener noreferrer"
              className="flex items-center justify-center gap-2 w-full py-3.5 bg-black dark:bg-white text-white dark:text-black font-black text-xs uppercase tracking-widest rounded-xl hover:bg-zinc-800 dark:hover:bg-slate-200 transition-all shadow-md">
              {fellowship.apply_url.startsWith('mailto:') ? '✉ Apply via Email' : 'Apply Now ↗'}
            </a>
          )}
          {fellowship.website && fellowship.website !== fellowship.apply_url && (
            <a href={fellowship.website} target="_blank" rel="noopener noreferrer"
              className="flex items-center justify-center gap-2 w-full py-3 border border-slate-200 dark:border-neutral-700 text-slate-600 dark:text-slate-300 font-black text-xs uppercase tracking-widest rounded-xl hover:border-black dark:hover:border-white hover:text-black dark:hover:text-white transition-all">
              Visit Official Website ↗
            </a>
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-4">
          {/* Deadline */}
          <div className="bg-white dark:bg-neutral-900 rounded-2xl border border-slate-100 dark:border-neutral-800 p-5">
            <p className="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-3">Deadline</p>
            {fellowship.rolling_deadline ? (
              <div className="flex items-center gap-2 px-3 py-2 rounded-xl text-[11px] font-semibold bg-sky-50 dark:bg-sky-900/20 text-sky-700 dark:text-sky-400 border border-sky-100 dark:border-sky-800">
                <span>📖</span><span>Rolling — year-round</span>
              </div>
            ) : fellowship.deadline ? (
              <>
                <p className="text-sm font-black text-black dark:text-white">
                  {new Date(fellowship.deadline).toLocaleDateString('en-US', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })}
                </p>
                {daysUntil !== null && (
                  <p className={`text-[11px] font-semibold mt-1 ${daysUntil < 0 ? 'text-slate-400' : daysUntil < 21 ? 'text-red-500' : 'text-emerald-600'}`}>
                    {daysUntil < 0 ? 'Deadline passed' : daysUntil === 0 ? 'Due today!' : `${daysUntil} days remaining`}
                  </p>
                )}
                {fellowship.date_confidence && fellowship.date_confidence !== 'high' && (
                  <p className="text-[10px] text-amber-500 mt-1">⚠ Date confidence: {fellowship.date_confidence}</p>
                )}
              </>
            ) : (
              <p className="text-[11px] text-slate-400">Not specified</p>
            )}
          </div>

          {/* Details */}
          <div className="bg-white dark:bg-neutral-900 rounded-2xl border border-slate-100 dark:border-neutral-800 p-5 space-y-3">
            <p className="text-[10px] font-black uppercase tracking-widest text-slate-400">Details</p>
            {fellowship.eligibility_type && (
              <div>
                <p className="text-[9px] text-slate-400 uppercase tracking-widest font-bold">Eligibility</p>
                <p className="text-xs text-slate-700 dark:text-slate-300 mt-0.5">{fellowship.eligibility_type}</p>
              </div>
            )}
            {fellowship.domain && (
              <div>
                <p className="text-[9px] text-slate-400 uppercase tracking-widest font-bold">Domain</p>
                <p className="text-xs text-slate-700 dark:text-slate-300 mt-0.5">{fellowship.domain}</p>
              </div>
            )}
            {fellowship.application_type && (
              <div>
                <p className="text-[9px] text-slate-400 uppercase tracking-widest font-bold">Application Type</p>
                <p className="text-xs text-slate-700 dark:text-slate-300 mt-0.5">{fellowship.application_type}</p>
              </div>
            )}
            {fellowship.india_eligible && fellowship.india_eligible !== 'Unknown' && (
              <div>
                <p className="text-[9px] text-slate-400 uppercase tracking-widest font-bold">India Eligible</p>
                <p className="text-xs text-slate-700 dark:text-slate-300 mt-0.5">{fellowship.india_eligible}</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default FellowshipDetail;
