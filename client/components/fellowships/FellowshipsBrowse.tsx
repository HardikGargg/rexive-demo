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
import { Search, Bookmark, SlidersHorizontal, X, ChevronDown } from 'lucide-react';

interface FellowshipsBrowseProps {
  dbUserId: number | null;
  hasProfile?: boolean;
}

// ─── Category badge ───────────────────────────────────────────────────────────
export const CategoryBadge: React.FC<{ category: FellowshipCategory | string }> = ({ category }) => {
  const style =
    category === 'Fellowship'   ? 'border-slate-200 text-[#0b1c30] bg-slate-50' :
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
      className={`group bg-white border border-[#c6c6cd] hover:border-[#006a61]/60 active:scale-[0.99] transition-all duration-200 p-3.5 md:p-4 rounded-xl flex flex-col gap-2.5 hover:shadow-md relative cursor-pointer ${isExpired ? 'opacity-60' : ''}`}
    >
      {/* Bookmark — always visible on mobile, hover-reveal on desktop */}
      <button
        onClick={handleFollow}
        disabled={loading}
        className={`absolute top-3 right-3 p-1.5 rounded-full bg-white shadow border transition-all z-10 ${
          following
            ? 'text-[#006a61] border-[#006a61]/35'
            : 'text-slate-300 hover:text-[#006a61] border-slate-100 md:opacity-0 md:group-hover:opacity-100'
        }`}
        title={following ? 'Unfollow' : 'Follow'}
      >
        <Bookmark className={`w-3.5 h-3.5 ${following ? 'fill-[#006a61]' : ''}`} />
      </button>
      {error && <p className="absolute top-10 right-3 text-[9px] text-red-500 font-semibold z-10">{error}</p>}

      {/* Top row: badges */}
      <div className="flex items-center gap-1.5 flex-wrap pr-7">
        <CategoryBadge category={fellowship.category} />
        <span className="text-[9px] font-semibold px-1.5 py-0.5 rounded bg-slate-50 border border-slate-100 text-slate-500">
          {countryFlag(fellowship.country)} {fellowship.country}
        </span>
        {/* Removed featured tag */}
      </div>

      {/* Name + funder */}
      <div className="pr-6">
        <h3 className="text-sm font-serif font-bold text-[#0b1c30] leading-snug line-clamp-2 group-hover:text-[#006a61] transition-colors">
          {fellowship.name}
        </h3>
        <p className="text-[11px] text-slate-400 mt-0.5 truncate">{fellowship.funder}</p>
      </div>

      {/* Description — hidden on mobile */}
      <p className="hidden md:block text-[11px] text-slate-400 line-clamp-2 leading-relaxed">{fellowship.description}</p>

      {/* Amount — only show real monetary values, not placeholder text */}
      {fellowship.amount &&
        !fellowship.amount.toLowerCase().includes('varies') &&
        !fellowship.amount.toLowerCase().includes('official') &&
        !fellowship.amount.toLowerCase().includes('http') &&
        !fellowship.amount.toLowerCase().includes('site') &&
        fellowship.amount.length < 35 && (
        <span className="hidden md:inline-flex text-[10px] font-bold px-2 py-1 rounded-lg border border-emerald-200 text-emerald-700 bg-emerald-50 w-fit uppercase tracking-wide">
          {fellowship.amount}
        </span>
      )}

      {/* Deadline */}
      <div className="mt-auto">
        {fellowship.rolling_deadline ? (
          <div className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-slate-50 text-[#0b1c30] border border-slate-200">
            Rolling — year-round
          </div>
        ) : daysUntil !== null && daysUntil > 0 ? (
          <div className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-[11px] font-semibold ${
            daysUntil < 21 ? 'bg-rose-50 text-rose-600 border border-rose-100' : 'bg-slate-50 text-[#0b1c30] border border-slate-200'
          }`}>
            {daysUntil < 21 ? `Closes in ${daysUntil}d` : `Deadline: ${daysUntil}d · ${new Date(fellowship.deadline!).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}`}
          </div>
        ) : fellowship.deadline ? (
          <div className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-slate-50 text-slate-400 border border-slate-100">
            Deadline passed
          </div>
        ) : null}
      </div>
    </article>
  );
};

// ─── Main ─────────────────────────────────────────────────────────────────────
const FellowshipsBrowse: React.FC<FellowshipsBrowseProps> = ({ dbUserId, hasProfile = false }) => {
  const navigate = useNavigate();
  const [fellowships,    setFellowships]    = useState<Fellowship[]>([]);
  const [loading,        setLoading]        = useState(true);
  const [recommended,    setRecommended]    = useState<DiscoverItem[]>([]);
  const [recLoading,     setRecLoading]     = useState(false);
  const [q,              setQ]              = useState('');
  const [categoryFilter, setCategoryFilter] = useState<FellowshipCategory | ''>('');
  const [countryFilter,  setCountryFilter]  = useState('');
  const [sort,           setSort]           = useState<'deadline_soonest' | 'name_az'>('deadline_soonest');
  const [hideExpired,    setHideExpired]    = useState(true);
  const [showFilters,    setShowFilters]    = useState(false);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const activeFilterCount = (categoryFilter ? 1 : 0) + (countryFilter ? 1 : 0) + (hideExpired ? 1 : 0);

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

  useEffect(() => {
    if (!hasProfile) return;
    setRecLoading(true);
    fetchRecommendedFellowships(12, 0.0)
      .then(setRecommended)
      .catch(console.error)
      .finally(() => setRecLoading(false));
  }, [hasProfile]);

  const handleFollowChange = (id: string, following: boolean) =>
    setFellowships(prev => prev.map(f => f.id === id ? { ...f, is_following: following } : f));

  const clearFilters = () => { setCategoryFilter(''); setCountryFilter(''); setHideExpired(false); };
  const featured = fellowships.filter(f => f.featured);
  const rest     = fellowships.filter(f => !f.featured);

  return (
    <div className="space-y-5 pb-10">

      {/* ── Page header ── */}
      <div className="pb-4 border-b border-slate-200">
        <h1 className="text-2xl md:text-3xl font-serif font-semibold text-[#0b1c30] tracking-tight">
          Explore Fellowships
        </h1>
        <p className="text-sm text-slate-500 mt-1 leading-relaxed hidden md:block">
          Discover rigorous funding opportunities, grants, and institutional support tailored to advancing your research.
        </p>
      </div>

      {/* ── Search row ── */}
      <div className="flex gap-2">
        <div className="relative flex-1 min-w-0">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
          <input
            value={q}
            onChange={e => setQ(e.target.value)}
            placeholder="Search fellowships, funders…"
            className="w-full pl-9 pr-4 py-2.5 text-sm bg-white border border-[#c6c6cd] rounded-xl focus:outline-none focus:border-[#006a61] transition-colors text-[#0b1c30] placeholder-slate-400 shadow-sm"
          />
        </div>

        {/* Sort — desktop only */}
        <select
          value={sort}
          onChange={e => setSort(e.target.value as 'deadline_soonest' | 'name_az')}
          className="hidden md:block text-xs font-semibold px-3 py-2 bg-white border border-[#c6c6cd] rounded-xl text-[#0b1c30] focus:outline-none focus:border-[#006a61] shadow-sm"
        >
          <option value="deadline_soonest">Earliest Deadline</option>
          <option value="name_az">A – Z</option>
        </select>

        {/* Filter button — mobile only */}
        <button
          onClick={() => setShowFilters(v => !v)}
          className={`md:hidden relative flex-shrink-0 flex items-center gap-1.5 px-3 py-2 rounded-xl border text-xs font-bold transition-all shadow-sm ${
            showFilters || activeFilterCount > 0
              ? 'bg-[#0b1c30] text-white border-[#0b1c30]'
              : 'bg-white text-slate-600 border-[#c6c6cd]'
          }`}
        >
          <SlidersHorizontal className="w-4 h-4" />
          {activeFilterCount > 0 && (
            <span className="w-4 h-4 bg-[#006a61] text-white text-[9px] font-black rounded-full flex items-center justify-center">
              {activeFilterCount}
            </span>
          )}
        </button>
      </div>

      {/* ── Mobile filter panel ── */}
      {showFilters && (
        <div className="md:hidden bg-white border border-[#c6c6cd] rounded-2xl p-4 space-y-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-black uppercase tracking-widest text-slate-400">Filters</span>
            <button onClick={() => setShowFilters(false)} className="p-1 text-slate-400 hover:text-slate-600 rounded">
              <X className="w-4 h-4" />
            </button>
          </div>

          {/* Sort */}
          <div>
            <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-2">Sort By</p>
            <div className="flex gap-2">
              {(['deadline_soonest', 'name_az'] as const).map(s => (
                <button key={s} onClick={() => setSort(s)}
                  className={`flex-1 py-2 rounded-lg text-[10px] font-bold uppercase tracking-wide border transition-all ${
                    sort === s ? 'bg-[#0b1c30] text-white border-[#0b1c30]' : 'bg-white text-slate-500 border-slate-200'
                  }`}>
                  {s === 'deadline_soonest' ? 'Earliest Deadline' : 'A – Z'}
                </button>
              ))}
            </div>
          </div>

          {/* Category */}
          <div>
            <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-2">Category</p>
            <div className="flex flex-wrap gap-1.5">
              {(['', ...ALL_CATEGORIES] as const).map(c => (
                <button key={c || 'all'} onClick={() => setCategoryFilter(c as FellowshipCategory | '')}
                  className={`px-3 py-1.5 rounded-lg text-[10px] font-bold uppercase tracking-wide border transition-all ${
                    categoryFilter === c
                      ? 'bg-[#0b1c30] text-white border-[#0b1c30]'
                      : 'bg-slate-50 text-slate-600 border-slate-200'
                  }`}>
                  {c || 'All'}
                </button>
              ))}
            </div>
          </div>

          {/* Region */}
          <div>
            <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-2">Region</p>
            <div className="relative">
              <select value={countryFilter} onChange={e => setCountryFilter(e.target.value)}
                className="w-full appearance-none text-sm px-3 py-2.5 pr-8 rounded-xl bg-white border border-[#c6c6cd] text-slate-700 focus:outline-none focus:border-[#006a61]">
                <option value="">All Regions</option>
                {ALL_COUNTRIES.map(c => <option key={c} value={c}>{countryFlag(c)} {c}</option>)}
              </select>
              <ChevronDown className="absolute right-2.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 pointer-events-none" />
            </div>
          </div>

          {/* Hide expired toggle */}
          <div className="flex items-center justify-between">
            <span className="text-sm font-semibold text-[#0b1c30]">Hide Expired</span>
            <button
              onClick={() => setHideExpired(v => !v)}
              className={`relative w-11 h-6 rounded-full transition-colors duration-200 ${hideExpired ? 'bg-[#006a61]' : 'bg-slate-200'}`}
            >
              <span className={`absolute top-0.5 left-0.5 w-5 h-5 bg-white rounded-full shadow transition-transform duration-200 ${hideExpired ? 'translate-x-5' : 'translate-x-0'}`} />
            </button>
          </div>

          {activeFilterCount > 0 && (
            <button onClick={clearFilters}
              className="w-full py-2 text-[11px] font-bold text-slate-400 hover:text-red-500 uppercase tracking-widest border border-dashed border-slate-200 rounded-xl transition-colors">
              Clear all filters ({activeFilterCount})
            </button>
          )}
        </div>
      )}

      {/* ── Category chips (both mobile scroll + desktop wrap) ── */}
      {/* Desktop */}
      <div className="hidden md:flex gap-1.5 flex-wrap items-center">
        {(['', ...ALL_CATEGORIES] as const).map(c => (
          <button key={c || 'all'} onClick={() => setCategoryFilter(c as FellowshipCategory | '')}
            className={`px-3 py-1.5 rounded-lg text-[10px] font-bold uppercase tracking-wide border transition-all ${
              categoryFilter === c
                ? 'bg-[#0b1c30] text-white border-[#0b1c30]'
                : 'bg-white text-slate-500 border-slate-200 hover:border-[#006a61]/40 hover:text-[#006a61]'
            }`}>
            {c || 'All'}
          </button>
        ))}
        <button onClick={() => setHideExpired(!hideExpired)}
          className={`px-3 py-1.5 rounded-lg text-[10px] font-bold uppercase tracking-wide border transition-all ${
            hideExpired ? 'bg-[#006a61] text-white border-[#006a61]' : 'bg-white text-slate-500 border-slate-200 hover:border-[#006a61]/40'
          }`}>
          Hide Expired
        </button>
        <div className="relative ml-1">
          <select value={countryFilter} onChange={e => setCountryFilter(e.target.value)}
            className="appearance-none text-[10px] font-semibold pl-2.5 pr-6 py-1.5 rounded-lg bg-white border border-slate-200 text-slate-500 focus:outline-none focus:border-[#006a61]">
            <option value="">All Regions</option>
            {ALL_COUNTRIES.map(c => <option key={c} value={c}>{countryFlag(c)} {c}</option>)}
          </select>
          <ChevronDown className="absolute right-1.5 top-1/2 -translate-y-1/2 w-3 h-3 text-slate-400 pointer-events-none" />
        </div>
        {activeFilterCount > 0 && (
          <button onClick={clearFilters} className="text-[10px] font-semibold text-slate-400 hover:text-red-500 transition-colors ml-1">
            Clear ({activeFilterCount})
          </button>
        )}
      </div>

      {/* Mobile — horizontal scroll chips with padding so first chip isn't clipped */}
      <div className="md:hidden overflow-x-auto scrollbar-hide">
        <div className="flex gap-2 w-max px-0.5 pb-1">
          {(['', ...ALL_CATEGORIES] as const).map(c => (
            <button key={c || 'all'} onClick={() => setCategoryFilter(c as FellowshipCategory | '')}
              className={`flex-shrink-0 px-3 py-1.5 rounded-lg text-[10px] font-bold uppercase tracking-wide border transition-all ${
                categoryFilter === c
                  ? 'bg-[#0b1c30] text-white border-[#0b1c30]'
                  : 'bg-white text-slate-500 border-slate-200'
              }`}>
              {c || 'All'}
            </button>
          ))}
        </div>
      </div>

      {/* ── Recommended strip ── */}
      {(hasProfile || recLoading) && (
        <div>
          <RecommendedSection
            title="Recommended for You"
            items={recommended} loading={recLoading}
            compact skeletonCount={4}
          />
        </div>
      )}

      {/* ── Results count ── */}
      {!loading && fellowships.length > 0 && (
        <p className="text-[11px] text-slate-400 font-semibold">
          {fellowships.length} result{fellowships.length !== 1 ? 's' : ''}
        </p>
      )}

      {/* ── Results grid ── */}
      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
          {[1,2,3,4,5,6].map(i => <div key={i} className="h-44 bg-slate-100 rounded-xl animate-pulse" />)}
        </div>
      ) : fellowships.length === 0 ? (
        <div className="bg-white border border-[#c6c6cd] rounded-xl p-12 text-center text-slate-400 space-y-3">
          <p className="text-sm font-semibold">No fellowships match the current filters.</p>
          <button onClick={clearFilters} className="text-xs text-[#006a61] font-bold hover:underline">Clear Filters</button>
        </div>
      ) : (
        <div className="space-y-8">
          {featured.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-3">
                <span className="w-2 h-2 rounded-full bg-amber-500 flex-shrink-0" />
                <h3 className="text-[11px] font-bold uppercase tracking-widest text-slate-400">Featured ({featured.length})</h3>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
                {featured.map(f => (
                  <FellowshipCard key={f.id} fellowship={f} dbUserId={dbUserId}
                    onClick={() => navigate(`/fellowships/${f.id}`)} onFollowChange={handleFollowChange} />
                ))}
              </div>
            </div>
          )}
          {rest.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-3">
                <span className="w-2 h-2 rounded-full bg-[#006a61] flex-shrink-0" />
                <h3 className="text-[11px] font-bold uppercase tracking-widest text-slate-400">All Results ({rest.length})</h3>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
                {rest.map(f => (
                  <FellowshipCard key={f.id} fellowship={f} dbUserId={dbUserId}
                    onClick={() => navigate(`/fellowships/${f.id}`)} onFollowChange={handleFollowChange} />
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      <p className="text-center text-[10px] text-slate-300 font-medium pt-4">
        Deadlines shown are approximate. Always verify on the official website before applying.
      </p>
    </div>
  );
};

export default FellowshipsBrowse;
