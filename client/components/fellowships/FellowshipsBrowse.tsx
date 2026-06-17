import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  fetchFellowships, toggleFollowFellowship,
  ALL_CATEGORIES, ALL_COUNTRIES, countryFlag,
} from '../../services/fellowshipService';
import { fetchRecommendedFellowships } from '../../services/discoverService';
import type { Fellowship, FellowshipCategory, FellowshipFilters } from '../../types';
import type { DiscoverItem } from '../../types';
import { RecommendedSection } from '../shared/RecommendedSection';
import { Search, Bookmark } from 'lucide-react';


interface FellowshipsBrowseProps {
  dbUserId: number | null;
  hasProfile?: boolean;
}

// ─── Category badge ───────────────────────────────────────────────────────────
export const CategoryBadge: React.FC<{ category: FellowshipCategory | string }> = ({ category }) => {
  const style =
    category === 'Fellowship'   ? 'border-[#d3e4fe] text-[#006a61] bg-[#e5eeff]' :
    category === 'Grant'        ? 'border-emerald-200 text-emerald-700 bg-emerald-50' :
    category === 'Scholarship'  ? 'border-amber-200 text-amber-700 bg-amber-50' :
    category === 'Award'        ? 'border-rose-200 text-rose-600 bg-rose-50' :
    category === 'Travel Grant' ? 'border-sky-200 text-sky-600 bg-sky-50' :
                                  'border-slate-200 text-slate-500 bg-slate-50';
  return (
    <span className={`text-[9px] font-bold px-1.5 py-0.5 rounded border uppercase tracking-widest ${style}`}>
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
    <article
      onClick={onClick}
      className={`group bg-white border border-[#c6c6cd] hover:border-[#006a61]/60 transition-all duration-300 p-5 rounded-xl flex flex-col justify-between hover:shadow-md relative cursor-pointer ${isExpired ? 'opacity-60' : ''}`}
    >
      {/* Follow button */}
      <button
        onClick={handleFollow}
        disabled={loading}
        className={`absolute top-4 right-4 p-1.5 rounded-full bg-white shadow border transition-all z-10 ${
          following
            ? 'text-[#006a61] border-[#006a61]/35 opacity-100'
            : 'text-slate-400 hover:text-[#006a61] border-slate-100 opacity-0 group-hover:opacity-100'
        }`}
        title={following ? 'Unfollow' : 'Follow'}
      >
        <Bookmark className={`w-4 h-4 ${following ? 'fill-[#006a61]' : ''}`} />
      </button>
      {error && <p className="absolute top-10 right-4 text-[9px] text-red-500 font-semibold z-10">⚠ {error}</p>}

      <div>
        {/* Badges */}
        <div className="flex items-center gap-2 mb-3">
          <CategoryBadge category={fellowship.category} />
          <span className="text-[9px] font-semibold px-1.5 py-0.5 rounded bg-slate-50 border border-slate-100 text-slate-500">
            {countryFlag(fellowship.country)} {fellowship.country}
          </span>
          {fellowship.featured && (
            <span className="text-[8px] font-bold bg-amber-500 text-white px-1.5 py-0.5 rounded uppercase tracking-widest">⭐ Featured</span>
          )}
        </div>

        {/* Name */}
        <h3 className="text-[15px] font-serif font-bold text-[#0b1c30] leading-tight line-clamp-2 group-hover:text-[#006a61] transition-colors mb-1">
          {fellowship.name}
        </h3>
        <p className="text-[11px] text-slate-400 mt-0.5 truncate">{fellowship.funder}</p>
      </div>

      {/* Description */}
      <p className="text-[11px] text-slate-400 line-clamp-2 leading-relaxed mt-2 pr-4">{fellowship.description}</p>

      {/* Amount badge */}
      {fellowship.amount && (
        <div className="mt-3">
          <span className="text-[10px] font-bold px-2.5 py-1.5 rounded-lg border border-emerald-200 text-emerald-700 bg-emerald-50 uppercase tracking-wide">
            {fellowship.amount}
          </span>
        </div>
      )}

      {/* Deadline bar */}
      {fellowship.rolling_deadline ? (
        <div className="mt-4 flex items-center gap-2 px-3 py-2 rounded-lg text-[11px] font-semibold bg-[#e5eeff] text-[#006a61] border border-[#d3e4fe]">
          <span>📖</span><span>Rolling — accepts year-round</span>
        </div>
      ) : daysUntil !== null && daysUntil > 0 ? (
        <div className={`mt-4 flex items-center gap-2 px-3 py-2 rounded-lg text-[11px] font-semibold ${
          daysUntil < 21 ? 'bg-rose-50 text-rose-600 border border-rose-100' : 'bg-[#e5eeff] text-[#006a61] border border-[#d3e4fe]'
        }`}>
          <span>{daysUntil < 21 ? '🔥' : '📅'}</span>
          <span>
            {daysUntil < 21 ? 'Closes in ' : 'Deadline: '}
            <strong>{daysUntil}d</strong>
            {daysUntil >= 21 && ` · ${new Date(fellowship.deadline!).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}`}
          </span>
        </div>
      ) : fellowship.deadline ? (
        <div className="mt-4 flex items-center gap-2 px-3 py-2 rounded-lg text-[11px] font-semibold bg-slate-50 text-slate-400 border border-slate-100">
          <span>⏳</span>
          <span>Deadline passed</span>
        </div>
      ) : null}
    </article>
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
  const navigate = useNavigate();
  const [fellowships,     setFellowships]     = useState<Fellowship[]>([]);
  const [loading,         setLoading]         = useState(true);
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

  const handleCardClick = (id: string) => navigate(`/fellowships/${id}`);

  return (
    <div className="space-y-8">
      {/* Header */}
      <header className="pb-6 border-b border-slate-200 flex flex-col md:flex-row md:items-end justify-between gap-6">
        <div>
          <h1 className="text-3xl font-serif font-semibold text-[#0b1c30] tracking-tight">Explore Fellowships</h1>
          <p className="text-sm text-slate-500 mt-2 leading-relaxed">
            Discover rigorous funding opportunities, grants, and institutional support tailored to advancing your research.
          </p>
        </div>
        <div className="flex items-center gap-3 w-full md:w-auto">
          <div className="relative w-full md:w-64">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={q}
              onChange={e => setQ(e.target.value)}
              placeholder="Search keywords…"
              className="w-full pl-9 pr-4 py-2 bg-white border border-[#c6c6cd] rounded-lg text-xs font-semibold focus:outline-none focus:border-[#006a61] focus:ring-1 focus:ring-[#006a61] shadow-sm"
            />
          </div>
          <select value={sort} onChange={e => setSort(e.target.value as 'deadline_soonest' | 'name_az')}
            className="text-xs font-semibold px-3 py-2 bg-white border border-[#c6c6cd] rounded-lg text-[#0b1c30] focus:outline-none focus:border-[#006a61] shadow-sm">
            <option value="deadline_soonest">Earliest Deadline</option>
            <option value="name_az">A – Z</option>
          </select>
        </div>
      </header>

      {/* Recommended strip */}
      {(hasProfile || recLoading) && (
        <RecommendedSection
          title="Recommended for You" emoji="✨"
          items={recommended} loading={recLoading}
          compact skeletonCount={4}
        />
      )}

      {/* Category chips */}
      <div className="flex gap-1 flex-wrap">
        {(['', ...ALL_CATEGORIES] as const).map(c => (
          <button key={c || 'all'} onClick={() => setCategoryFilter(c as FellowshipCategory | '')}
            className={`px-3 py-1.5 rounded-lg text-[10px] font-bold uppercase tracking-widest transition-all border ${
              categoryFilter === c
                ? 'bg-[#0b1c30] text-white border-[#0b1c30]'
                : 'bg-white text-slate-500 border-slate-200 hover:border-[#006a61]/40 hover:text-[#006a61]'
            }`}>
            {c || 'All'}
          </button>
        ))}
        <button onClick={() => setHideExpired(!hideExpired)}
          className={`px-3 py-1.5 rounded-lg text-[10px] font-bold uppercase tracking-widest transition-all border ml-1 ${
            hideExpired ? 'bg-[#006a61] text-white border-[#006a61]' : 'bg-white text-slate-500 border-slate-200 hover:border-[#006a61]/40'
          }`}>
          Hide Expired
        </button>
        <select value={countryFilter} onChange={e => setCountryFilter(e.target.value)}
          className="text-[10px] font-semibold px-2.5 py-1 rounded-lg bg-white border border-slate-200 text-slate-500 focus:outline-none focus:border-[#006a61] ml-1">
          <option value="">🌐 All Regions</option>
          {ALL_COUNTRIES.map(c => <option key={c} value={c}>{countryFlag(c)} {c}</option>)}
        </select>
      </div>

      {/* Results */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
          {[1,2,3,4,5,6].map(i => <div key={i} className="h-48 bg-slate-100 rounded-xl animate-pulse" />)}
        </div>
      ) : fellowships.length === 0 ? (
        <div className="bg-white border border-[#c6c6cd] rounded-xl p-16 text-center text-slate-400 space-y-3">
          <p className="text-4xl">🎓</p>
          <p className="text-sm font-semibold">No fellowships found matching the filters.</p>
          <button onClick={() => { setCategoryFilter(''); setCountryFilter(''); setHideExpired(false); }}
            className="text-xs text-[#006a61] font-bold hover:underline">Clear Filters</button>
        </div>
      ) : (
        <div className="space-y-8">
          {featured.length > 0 && (
            <div>
              <div className="flex items-center gap-3 mb-4">
                <span className="w-2 h-2 rounded-full bg-amber-500" />
                <h3 className="text-[11px] font-bold uppercase tracking-widest text-slate-400">Featured ({featured.length})</h3>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
                {featured.map(f => <FellowshipCard key={f.id} fellowship={f} dbUserId={dbUserId} onClick={() => handleCardClick(f.id)} onFollowChange={handleFollowChange} />)}
              </div>
            </div>
          )}
          {rest.length > 0 && (
            <div>
              <div className="flex items-center gap-3 mb-4">
                <span className="w-2 h-2 rounded-full bg-[#006a61]" />
                <h3 className="text-[11px] font-bold uppercase tracking-widest text-slate-400">All Results ({rest.length})</h3>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
                {rest.map(f => <FellowshipCard key={f.id} fellowship={f} dbUserId={dbUserId} onClick={() => handleCardClick(f.id)} onFollowChange={handleFollowChange} />)}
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
