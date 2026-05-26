import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
  fetchFellowships, toggleFollowFellowship,
  ALL_CATEGORIES, ALL_COUNTRIES, countryFlag,
} from '../../services/fellowshipService';
import { fetchRecommendedFellowships } from '../../services/discoverService';
import type { Fellowship, FellowshipCategory, FellowshipFilters } from '../../types';
import type { DiscoverItem } from '../../types';
import FellowshipDetail from './FellowshipDetail';
import { RecommendedSection } from '../shared/RecommendedSection';

interface FellowshipsBrowseProps {
  dbUserId: number | null;
  hasProfile?: boolean;
}

// ─── Category badge ───────────────────────────────────────────────────────────
export const CategoryBadge: React.FC<{ category: FellowshipCategory | string }> = ({ category }) => {
  const style =
    category === 'Fellowship'   ? 'border-violet-300 text-violet-600 dark:text-violet-400 bg-violet-50 dark:bg-violet-900/20 dark:border-violet-700' :
    category === 'Grant'        ? 'border-emerald-300 text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-900/20 dark:border-emerald-700' :
    category === 'Scholarship'  ? 'border-amber-300 text-amber-600 dark:text-amber-400 bg-amber-50 dark:bg-amber-900/20 dark:border-amber-700' :
    category === 'Award'        ? 'border-rose-300 text-rose-600 dark:text-rose-400 bg-rose-50 dark:bg-rose-900/20 dark:border-rose-700' :
    category === 'Travel Grant' ? 'border-sky-300 text-sky-600 dark:text-sky-400 bg-sky-50 dark:bg-sky-900/20 dark:border-sky-700' :
                                  'border-slate-200 text-slate-500 bg-slate-50 dark:bg-neutral-800 dark:border-neutral-700';
  return (
    <span className={`text-[9px] font-black px-1.5 py-0.5 rounded border uppercase tracking-widest ${style}`}>
      {category}
    </span>
  );
};

// ─── Fellowship card ──────────────────────────────────────────────────────────
const FellowshipCard: React.FC<{
  fellowship: Fellowship;
  dbUserId: number | null;
  onClick: () => void;
  onFollowChange: (id: string, following: boolean) => void;
}> = ({ fellowship, dbUserId, onClick, onFollowChange }) => {
  const [following, setFollowing] = useState(!!fellowship.is_following);
  const [loading, setLoading]     = useState(false);
  const [error, setError]         = useState<string | null>(null);

  const now = Date.now();
  const daysUntil = fellowship.rolling_deadline || !fellowship.deadline
    ? null
    : Math.ceil((new Date(fellowship.deadline).getTime() - now) / 86400000);
  const isExpired = daysUntil !== null && daysUntil <= 0;

  const handleFollow = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!dbUserId) { setError('Log in to follow'); setTimeout(() => setError(null), 3000); return; }
    setLoading(true);
    try {
      const res = await toggleFollowFellowship(fellowship.id, dbUserId);
      const isNow = res.action === 'followed';
      setFollowing(isNow);
      onFollowChange(fellowship.id, isNow);
    } catch { setError('Failed'); setTimeout(() => setError(null), 3000); }
    finally   { setLoading(false); }
  };

  return (
    <div
      onClick={onClick}
      className={`group bg-white dark:bg-neutral-900 border border-slate-100 dark:border-neutral-800 rounded-2xl p-5 cursor-pointer hover:shadow-md hover:border-slate-200 dark:hover:border-neutral-700 transition-all duration-200 flex flex-col gap-3 ${isExpired ? 'opacity-60' : ''}`}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex items-center gap-1.5 mb-1 flex-wrap">
            <CategoryBadge category={fellowship.category} />
            <span className="text-[9px] font-semibold px-1.5 py-0.5 rounded bg-slate-50 dark:bg-neutral-800 border border-slate-100 dark:border-neutral-700 text-slate-500 dark:text-slate-400">
              {countryFlag(fellowship.country)} {fellowship.country}
            </span>
            {fellowship.featured && (
              <span className="text-[8px] font-black bg-gradient-to-r from-amber-500 to-orange-500 text-white px-1.5 py-0.5 rounded uppercase tracking-widest">⭐ Featured</span>
            )}
          </div>
          <h3 className="text-[15px] font-black text-black dark:text-white tracking-tight leading-tight group-hover:text-violet-600 dark:group-hover:text-violet-400 transition-colors">
            {fellowship.name}
          </h3>
          <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">{fellowship.funder}</p>
        </div>
        <div className="flex flex-col items-end gap-1.5 flex-shrink-0">
          {fellowship.amount && (
            <span className="text-[10px] font-black px-2.5 py-1.5 rounded-lg border border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-900/20 uppercase tracking-wide whitespace-nowrap">
              {fellowship.amount}
            </span>
          )}
          <button onClick={handleFollow} disabled={loading}
            className={`text-[10px] font-black px-3 py-1.5 rounded-lg border transition-all uppercase tracking-widest disabled:opacity-60 ${
              following ? 'bg-black dark:bg-white text-white dark:text-black border-black dark:border-white' : 'bg-white dark:bg-neutral-800 text-slate-600 dark:text-slate-300 border-slate-200 dark:border-neutral-700 hover:border-violet-400 hover:text-violet-600'
            }`}>
            {loading ? <span className="w-2.5 h-2.5 border-2 border-current border-t-transparent rounded-full animate-spin inline-block" /> : following ? '✓ Following' : '+ Follow'}
          </button>
          {error && <p className="text-[9px] text-red-500 font-semibold">⚠ {error}</p>}
        </div>
      </div>

      <p className="text-[11px] text-slate-500 dark:text-slate-400 leading-relaxed line-clamp-2">{fellowship.description}</p>

      {fellowship.rolling_deadline ? (
        <div className="flex items-center gap-2 px-3 py-2 rounded-xl text-[11px] font-semibold bg-sky-50 dark:bg-sky-900/20 text-sky-700 dark:text-sky-400 border border-sky-100 dark:border-sky-800">
          <span>📖</span><span>Rolling deadline — accepts applications year-round</span>
        </div>
      ) : daysUntil !== null && daysUntil > 0 ? (
        <div className={`flex items-center gap-2 px-3 py-2 rounded-xl text-[11px] font-semibold ${
          daysUntil < 21 ? 'bg-red-50 dark:bg-red-900/20 text-red-600 dark:text-red-400 border border-red-100 dark:border-red-800' : 'bg-emerald-50 dark:bg-emerald-900/20 text-emerald-700 dark:text-emerald-400 border border-emerald-100 dark:border-emerald-800'
        }`}>
          <span>{daysUntil < 21 ? '🔥' : '📅'}</span>
          <span>
            {daysUntil < 21 ? 'Deadline in ' : 'Deadline: '}
            <strong>{daysUntil} days</strong>
            {daysUntil >= 21 && ` · ${new Date(fellowship.deadline!).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}`}
          </span>
        </div>
      ) : fellowship.deadline ? (
        <div className="flex items-center gap-2 px-3 py-2 rounded-xl text-[11px] font-semibold bg-slate-50 dark:bg-neutral-800 text-slate-400 border border-slate-100 dark:border-neutral-700">
          <span>⏳</span>
          <span>Deadline passed · {new Date(fellowship.deadline).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}</span>
        </div>
      ) : null}
    </div>
  );
};

// ─── Filter bar ───────────────────────────────────────────────────────────────
const FilterBar: React.FC<{
  q: string; onQChange: (v: string) => void;
  categoryFilter: FellowshipCategory | ''; onCategoryChange: (v: FellowshipCategory | '') => void;
  countryFilter: string; onCountryChange: (v: string) => void;
  hideExpired: boolean; onHideExpiredChange: (v: boolean) => void;
  sort: 'deadline_soonest' | 'name_az'; onSortChange: (v: 'deadline_soonest' | 'name_az') => void;
}> = ({ q, onQChange, categoryFilter, onCategoryChange, countryFilter, onCountryChange, hideExpired, onHideExpiredChange, sort, onSortChange }) => {
  const activeCount = (categoryFilter ? 1 : 0) + (countryFilter ? 1 : 0) + (hideExpired ? 1 : 0);

  return (
    <div className="space-y-3">
      <div className="flex gap-3 flex-wrap">
        <div className="relative flex-1 min-w-0">
          <svg className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
          <input value={q} onChange={e => onQChange(e.target.value)} placeholder="Search fellowships, funders…"
            className="w-full pl-9 pr-4 py-2.5 text-sm bg-white dark:bg-neutral-900 border border-slate-200 dark:border-neutral-700 rounded-xl focus:outline-none focus:border-violet-400 dark:focus:border-violet-500 transition-colors text-slate-900 dark:text-slate-100 placeholder-slate-400" />
        </div>
        <select value={sort} onChange={e => onSortChange(e.target.value as 'deadline_soonest' | 'name_az')}
          className="text-[11px] font-black uppercase tracking-widest px-3 py-2 rounded-xl bg-white dark:bg-neutral-900 border border-slate-200 dark:border-neutral-700 text-slate-600 dark:text-slate-300 focus:outline-none focus:border-violet-400">
          <option value="deadline_soonest">Earliest Deadline</option>
          <option value="name_az">A – Z</option>
        </select>
      </div>

      <div className="flex gap-1 bg-slate-100 dark:bg-neutral-900 p-1 rounded-xl w-fit flex-wrap">
        {(['', ...ALL_CATEGORIES] as const).map(c => (
          <button key={c || 'all'} onClick={() => onCategoryChange(c as FellowshipCategory | '')}
            className={`px-3 py-1.5 rounded-lg text-[11px] font-black uppercase tracking-widest transition-all ${
              categoryFilter === c ? 'bg-white dark:bg-black text-black dark:text-white shadow-sm' : 'text-slate-400 hover:text-slate-600'
            }`}>{c || 'All'}</button>
        ))}
      </div>

      <div className="flex flex-wrap gap-2 items-center">
        <select value={countryFilter} onChange={e => onCountryChange(e.target.value)}
          className="text-[10px] font-black uppercase tracking-widest px-2.5 py-1 rounded-lg bg-white dark:bg-neutral-900 border border-slate-200 dark:border-neutral-700 text-slate-500 dark:text-slate-300 focus:outline-none focus:border-violet-400">
          <option value="">🌐 All Regions</option>
          {ALL_COUNTRIES.map(c => <option key={c} value={c}>{countryFlag(c)} {c}</option>)}
        </select>
        <button onClick={() => onHideExpiredChange(!hideExpired)}
          className={`text-[10px] font-black px-2.5 py-1 rounded-lg border uppercase tracking-widest transition-all ${
            hideExpired ? 'bg-emerald-600 text-white border-emerald-600' : 'bg-white dark:bg-neutral-900 text-slate-500 border-slate-200 dark:border-neutral-700 hover:border-emerald-400'
          }`}>Hide Expired</button>
        {activeCount > 0 && (
          <button onClick={() => { onCategoryChange(''); onCountryChange(''); onHideExpiredChange(false); }}
            className="text-[10px] font-semibold text-slate-400 hover:text-slate-600 transition-colors ml-1">
            Clear ({activeCount})
          </button>
        )}
      </div>
    </div>
  );
};

// ─── Main ─────────────────────────────────────────────────────────────────────
const FellowshipsBrowse: React.FC<FellowshipsBrowseProps> = ({ dbUserId, hasProfile = false }) => {
  const [fellowships,     setFellowships]     = useState<Fellowship[]>([]);
  const [loading,         setLoading]         = useState(true);
  const [selectedId,      setSelectedId]      = useState<string | null>(null);
  const [recommended,     setRecommended]     = useState<DiscoverItem[]>([]);
  const [recLoading,      setRecLoading]      = useState(false);
  const [q,               setQ]               = useState('');
  const [categoryFilter,  setCategoryFilter]  = useState<FellowshipCategory | ''>('');
  const [countryFilter,   setCountryFilter]   = useState('');
  const [sort,            setSort]            = useState<'deadline_soonest' | 'name_az'>('deadline_soonest');
  const [hideExpired,     setHideExpired]     = useState(true);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const load = useCallback(async (filters: FellowshipFilters) => {
    setLoading(true);
    try {
      const data = await fetchFellowships(filters);
      setFellowships(data);
    } catch (e) { console.error('Fellowships load error:', e); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      load({ q: q || undefined, category: categoryFilter, country: countryFilter || undefined, hide_expired: hideExpired, sort, limit: 200 });
    }, q ? 300 : 0);
    return () => { if (debounceRef.current) clearTimeout(debounceRef.current); };
  }, [q, categoryFilter, countryFilter, hideExpired, sort, load]);

  // Load recommendations if profile exists
  useEffect(() => {
    if (!hasProfile) return;
    setRecLoading(true);
    fetchRecommendedFellowships(12, 0.15)
      .then(setRecommended)
      .catch(console.error)
      .finally(() => setRecLoading(false));
  }, [hasProfile]);

  const handleFollowChange = (id: string, following: boolean) => {
    setFellowships(prev => prev.map(f => f.id === id ? { ...f, is_following: following } : f));
  };

  const featured = fellowships.filter(f => f.featured);
  const rest     = fellowships.filter(f => !f.featured);

  if (selectedId) {
    return <FellowshipDetail fellowshipId={selectedId} dbUserId={dbUserId} onBack={() => setSelectedId(null)} />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-black text-black dark:text-white tracking-tight">Fellowships & Grants</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">Track deadlines for fellowships, grants, and travel awards worldwide.</p>
      </div>

      {/* Recommended for You strip */}
      {(hasProfile || recLoading) && (
        <RecommendedSection
          title="Recommended for You"
          emoji="✨"
          items={recommended}
          loading={recLoading}
          compact
          skeletonCount={4}
        />
      )}
      <FilterBar q={q} onQChange={setQ} categoryFilter={categoryFilter} onCategoryChange={setCategoryFilter}
        countryFilter={countryFilter} onCountryChange={setCountryFilter}
        hideExpired={hideExpired} onHideExpiredChange={setHideExpired}
        sort={sort} onSortChange={setSort} />

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {[1,2,3,4,5,6].map(i => <div key={i} className="h-36 bg-slate-100 dark:bg-neutral-900 rounded-2xl animate-pulse" />)}
        </div>
      ) : fellowships.length === 0 ? (
        <div className="text-center py-16 text-slate-400">
          <p className="text-4xl mb-3">🎓</p>
          <p className="font-medium">No fellowships found</p>
          <p className="text-sm mt-1">Try adjusting the filters above.</p>
        </div>
      ) : (
        <div className="space-y-8">
          {featured.length > 0 && (
            <div>
              <div className="flex items-center gap-3 mb-4">
                <span className="w-2 h-2 rounded-full bg-amber-500" />
                <h3 className="text-[11px] font-black uppercase tracking-widest text-slate-400">Featured ({featured.length})</h3>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {featured.map(f => <FellowshipCard key={f.id} fellowship={f} dbUserId={dbUserId} onClick={() => setSelectedId(f.id)} onFollowChange={handleFollowChange} />)}
              </div>
            </div>
          )}
          {rest.length > 0 && (
            <div>
              <div className="flex items-center gap-3 mb-4">
                <span className="w-2 h-2 rounded-full bg-violet-500" />
                <h3 className="text-[11px] font-black uppercase tracking-widest text-slate-400">All Results ({rest.length})</h3>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {rest.map(f => <FellowshipCard key={f.id} fellowship={f} dbUserId={dbUserId} onClick={() => setSelectedId(f.id)} onFollowChange={handleFollowChange} />)}
              </div>
            </div>
          )}
        </div>
      )}
      <div className="text-center py-4">
        <p className="text-[10px] text-slate-300 dark:text-slate-600 font-medium">
          Deadlines shown are approximate. Always verify on the official website before applying.
        </p>
      </div>
    </div>
  );
};

export default FellowshipsBrowse;
