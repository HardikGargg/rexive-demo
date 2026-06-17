import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  fetchAllVenues, fetchResearchAreas, toggleFollowVenue,
} from '../../services/venueService';
import { fetchRecommendedVenues } from '../../services/discoverService';
import type { Venue, ResearchArea, VenueFilters, VenueSort } from '../../types';
import type { DiscoverItem } from '../../types';
import {
  Search,
  MapPin,
  Calendar,
  Bookmark,
  SlidersHorizontal,
  Clock,
  AlertCircle,
  ChevronDown,
  ChevronUp,
  BookOpen,
} from 'lucide-react';

interface VenuesBrowseProps {
  dbUserId: number | null;
  hasProfile?: boolean;
}

// ─── Rank badge ───────────────────────────────────────────────────────────────
const RankBadge: React.FC<{ rank: string | null }> = ({ rank }) => {
  if (!rank || rank === 'N/A') return null;
  const style =
    rank === 'A*' ? 'border-amber-400 text-amber-600 bg-amber-50' :
    rank === 'A'  ? 'border-[#d3e4fe] text-[#006a61] bg-[#e5eeff]' :
    rank === 'B'  ? 'border-slate-200 text-slate-600 bg-slate-50' :
                    'border-slate-200 text-slate-400 bg-slate-50';
  return (
    <span className={`text-[9px] font-bold px-1.5 py-0.5 rounded border uppercase tracking-widest ${style}`}>
      {rank}
    </span>
  );
};

// ─── Venue Card ───────────────────────────────────────────────────────────────
const VenueCard: React.FC<{
  venue: Venue;
  dbUserId: number | null;
  areaMap: Record<string, string>;
  onFollowChange: (id: string, following: boolean) => void;
}> = ({ venue, dbUserId, areaMap, onFollowChange }) => {
  const navigate   = useNavigate();
  const [following, setFollowing] = useState(!!venue.is_following);
  const [loading,   setLoading]   = useState(false);

  const handleFollow = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!dbUserId) return;
    setLoading(true);
    try {
      const res  = await toggleFollowVenue(venue.id, dbUserId);
      const isNow = res.action === 'followed';
      setFollowing(isNow);
      onFollowChange(venue.id, isNow);
    } catch (e) { console.error(e); }
    finally  { setLoading(false); }
  };

  const deadline  = venue.next_deadline;
  const daysUntil = deadline
    ? Math.ceil((new Date(deadline).getTime() - Date.now()) / 86400000)
    : null;

  const displayAreas = (venue.area_slugs || []).slice(0, 3).map(s => areaMap[s]).filter(Boolean);
  const hasClosingSoon = daysUntil !== null && daysUntil > 0 && daysUntil < 14;

  return (
    <article
      onClick={() => navigate(`/venues/${venue.id}`)}
      className="bg-white border border-[#c6c6cd] hover:border-[#006a61] transition-all duration-300 p-6 rounded-xl flex flex-col justify-between h-[300px] hover:shadow-md relative group cursor-pointer"
    >
      <button
        onClick={handleFollow}
        disabled={loading}
        className={`absolute top-5 right-5 p-1.5 rounded-full bg-white shadow border border-slate-100 transition-all z-10 ${
          following
            ? 'text-[#006a61] opacity-100 border-[#006a61]/35'
            : 'text-slate-400 hover:text-[#006a61] opacity-0 group-hover:opacity-100'
        }`}
        title={following ? 'Unfollow' : 'Follow venue'}
      >
        <Bookmark className={`w-4 h-4 ${following ? 'fill-[#006a61]' : ''}`} />
      </button>

      <div>
        <div className="flex flex-wrap items-center gap-2 mb-3.5">
          <span className={`px-2 py-0.5 rounded text-[9px] font-bold select-none uppercase tracking-wide border ${
              venue.type === 'conference'
                ? 'bg-[#e5eeff] text-blue-900 border-[#d3e4fe]'
                : 'bg-emerald-50 text-emerald-800 border-emerald-100'
            }`}
          >
            {venue.acronym} • {venue.type}
          </span>
          <RankBadge rank={venue.core_rank} />
          {venue.open_submission && (
            <span className="text-[9px] font-bold bg-emerald-600 text-white px-1.5 py-0.5 rounded uppercase tracking-widest">CFP Open</span>
          )}
        </div>

        <h3 className="text-[15px] font-serif font-bold text-[#0b1c30] leading-tight line-clamp-2 group-hover:text-[#006a61] transition-all mb-1">
          {venue.full_name}
        </h3>

        <div className="flex items-center flex-wrap gap-x-2 gap-y-1 text-xs text-slate-400 select-none mt-1">
          {displayAreas.map(label => (
            <span key={label} className="text-[10px] text-slate-500 bg-slate-50 border border-slate-200 px-1.5 py-0.5 rounded flex items-center">
              {label}
            </span>
          ))}
        </div>
      </div>

      <p className="text-[11px] text-slate-400 line-clamp-2 leading-relaxed mt-2 pr-2 select-none">
        Target venue for academic paper submissions and reviewing focus cycles.
      </p>

      {/* Footer stats */}
      <div className="mt-4 pt-3.5 border-t border-slate-100 flex items-end justify-between select-none">
        <div className="space-y-0.5">
          <span className="text-[9px] font-bold text-slate-400 uppercase tracking-widest block">Format</span>
          <span className="text-xs font-bold text-[#0b1c30]">{venue.type === 'conference' ? 'Conference' : 'Journal'}</span>
        </div>
        
        <div className="text-right space-y-0.5">
          <span className={`text-[9px] font-bold uppercase tracking-widest block ${
            hasClosingSoon ? 'text-rose-600' : 'text-slate-400'
          }`}>
            {hasClosingSoon ? '🚨 Closing Soon' : 'Submission Deadline'}
          </span>
          <span className={`text-[12.5px] font-semibold ${
            hasClosingSoon ? 'text-rose-600 font-extrabold' : 'text-[#006a61] font-bold'
          }`}>
            {deadline ? new Date(deadline).toLocaleDateString() : 'Year-round'}
          </span>
        </div>
      </div>
    </article>
  );
};

// ─── Sidebar Filters ──────────────────────────────────────────────────────────
const TIERS = ['A*', 'A', 'B', 'C'];

const FilterSidebar: React.FC<{
  q: string; onQChange: (v: string) => void;
  typeFilter: '' | 'conference' | 'journal'; onTypeChange: (v: '' | 'conference' | 'journal') => void;
  tierFilter: string[]; onTierChange: (v: string[]) => void;
  areaFilter: string[]; onAreaChange: (v: string[]) => void;
  openOnly: boolean; onOpenOnlyChange: (v: boolean) => void;
  sort: VenueSort; onSortChange: (v: VenueSort) => void;
  areas: ResearchArea[];
  activeCount: number;
  onClear: () => void;
}> = ({ q, onQChange, typeFilter, onTypeChange, tierFilter, onTierChange, areaFilter, onAreaChange, openOnly, onOpenOnlyChange, sort, onSortChange, areas, activeCount, onClear }) => {
  const [typeOpen, setTypeOpen]   = useState(true);
  const [tierOpen, setTierOpen]   = useState(true);
  const [areaOpen, setAreaOpen]   = useState(false);

  const toggleTier = (t: string) =>
    onTierChange(tierFilter.includes(t) ? tierFilter.filter(x => x !== t) : [...tierFilter, t]);
  const toggleArea = (s: string) =>
    onAreaChange(areaFilter.includes(s) ? areaFilter.filter(x => x !== s) : [...areaFilter, s]);

  return (
    <aside className="w-full lg:w-64 shrink-0 bg-white border border-[#c6c6cd] rounded-xl p-5 shadow-sm space-y-6">
      <div className="flex items-center justify-between pb-3 border-b border-slate-100">
        <span className="text-[11px] font-bold tracking-wider text-slate-400 uppercase">Filters Matrix</span>
        {activeCount > 0 && (
          <button onClick={onClear} className="text-xs font-bold text-teal-600 hover:text-teal-700 transition-colors">
            Clear All ({activeCount})
          </button>
        )}
      </div>

      <div className="space-y-3.5">
        <button onClick={() => setTypeOpen(!typeOpen)} className="w-full flex justify-between items-center text-left">
          <span className="text-xs font-bold text-[#0b1c30]">Venue Type</span>
          {typeOpen ? <ChevronUp className="w-3.5 h-3.5 text-slate-400" /> : <ChevronDown className="w-3.5 h-3.5 text-slate-400" />}
        </button>
        {typeOpen && (
          <div className="space-y-2.5 pl-0.5">
            {(['', 'conference', 'journal'] as const).map(f => (
              <label key={f || 'all'} className="flex items-center space-x-2.5 text-xs text-slate-600 font-medium cursor-pointer select-none hover:text-[#0b1c30] transition-colors leading-none">
                <input
                  type="radio"
                  name="type"
                  checked={typeFilter === f}
                  onChange={() => onTypeChange(f)}
                  className="accent-[#006a61] cursor-pointer"
                />
                <span className="capitalize">{f || 'All'}</span>
              </label>
            ))}
          </div>
        )}
      </div>

      <div className="space-y-3.5 pt-4 border-t border-slate-100">
        <button onClick={() => setTierOpen(!tierOpen)} className="w-full flex justify-between items-center text-left">
          <span className="text-xs font-bold text-[#0b1c30]">CORE Rank</span>
          {tierOpen ? <ChevronUp className="w-3.5 h-3.5 text-slate-400" /> : <ChevronDown className="w-3.5 h-3.5 text-slate-400" />}
        </button>
        {tierOpen && (
          <div className="space-y-2.5 pl-0.5">
            {TIERS.map(t => (
              <label key={t} className="flex items-center space-x-2.5 text-xs text-slate-600 font-medium cursor-pointer select-none hover:text-[#0b1c30] transition-colors leading-none">
                <input
                  type="checkbox"
                  checked={tierFilter.includes(t)}
                  onChange={() => toggleTier(t)}
                  className="rounded border-[#c6c6cd] text-[#006a61] focus:ring-[#006a61]/40 w-3.5 h-3.5 cursor-pointer accent-[#006a61]"
                />
                <span>CORE {t}</span>
              </label>
            ))}
          </div>
        )}
      </div>

      <div className="space-y-3.5 pt-4 border-t border-slate-100">
        <label className="flex items-center space-x-2.5 text-xs text-slate-600 font-medium cursor-pointer select-none hover:text-[#0b1c30] transition-colors leading-none">
          <input
            type="checkbox"
            checked={openOnly}
            onChange={e => onOpenOnlyChange(e.target.checked)}
            className="rounded border-[#c6c6cd] text-[#006a61] focus:ring-[#006a61]/40 w-3.5 h-3.5 cursor-pointer accent-[#006a61]"
          />
          <span>CFP Open Only</span>
        </label>
      </div>

      {areas.length > 0 && (
        <div className="space-y-3.5 pt-4 border-t border-slate-100">
          <button onClick={() => setAreaOpen(!areaOpen)} className="w-full flex justify-between items-center text-left">
            <span className="text-xs font-bold text-[#0b1c30]">Research Areas</span>
            {areaOpen ? <ChevronUp className="w-3.5 h-3.5 text-slate-400" /> : <ChevronDown className="w-3.5 h-3.5 text-slate-400" />}
          </button>
          {areaOpen && (
            <div className="space-y-2.5 pl-0.5">
              {areas.map(ra => (
                <label key={ra.slug} className="flex items-center space-x-2.5 text-xs text-slate-600 font-medium cursor-pointer select-none hover:text-[#0b1c30] transition-colors leading-none">
                  <input
                    type="checkbox"
                    checked={areaFilter.includes(ra.slug)}
                    onChange={() => toggleArea(ra.slug)}
                    className="rounded border-[#c6c6cd] text-[#006a61] focus:ring-[#006a61]/40 w-3.5 h-3.5 cursor-pointer accent-[#006a61]"
                  />
                  <span>{ra.label}</span>
                </label>
              ))}
            </div>
          )}
        </div>
      )}
    </aside>
  );
};

// ─── Main ─────────────────────────────────────────────────────────────────────
const VenuesBrowse: React.FC<VenuesBrowseProps> = ({ dbUserId, hasProfile = false }) => {
  const [venues,      setVenues]      = useState<Venue[]>([]);
  const [areas,       setAreas]       = useState<ResearchArea[]>([]);
  const [loading,     setLoading]     = useState(true);

  const [q,          setQ]          = useState('');
  const [typeFilter, setTypeFilter] = useState<'' | 'conference' | 'journal'>('');
  const [tierFilter, setTierFilter] = useState<string[]>([]);
  const [areaFilter, setAreaFilter] = useState<string[]>([]);
  const [openOnly,   setOpenOnly]   = useState(false);
  const [sort,       setSort]       = useState<VenueSort>('acronym');
  const [showFilters, setShowFilters] = useState(false);

  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const areaMap: Record<string, string> = {};
  areas.forEach(a => { areaMap[a.slug] = a.label; });

  const load = useCallback(async (filters: VenueFilters) => {
    setLoading(true);
    try {
      const data = await fetchAllVenues(filters);
      setVenues(data);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => {
    fetchResearchAreas().then(setAreas).catch(console.error);
  }, []);

  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      load({
        type: typeFilter || null,
        core_tier: tierFilter.length ? tierFilter : undefined,
        area_slug: areaFilter.length ? areaFilter : undefined,
        q: q || undefined,
        open_submission: openOnly || null,
        sort,
      });
    }, q ? 300 : 0);
    return () => { if (debounceRef.current) clearTimeout(debounceRef.current); };
  }, [q, typeFilter, tierFilter, areaFilter, openOnly, sort, load]);

  const handleFollowChange = (id: string, following: boolean) => {
    setVenues(prev => prev.map(v => v.id === id ? { ...v, is_following: following } : v));
  };

  const clearAll = () => { setTypeFilter(''); setTierFilter([]); setAreaFilter([]); setOpenOnly(false); setQ(''); };
  const activeCount = (typeFilter ? 1 : 0) + tierFilter.length + areaFilter.length + (openOnly ? 1 : 0);

  const toggleSort = () => {
    setSort(prev => {
      if (prev === 'deadline_soonest') return 'acronym';
      if (prev === 'acronym') return 'tier';
      return 'deadline_soonest';
    });
  };

  return (
    <div className="p-6 md:p-10 max-w-[1440px] mx-auto space-y-8 flex flex-col h-full min-h-[500px]">
      <header className="pb-8 border-b border-slate-200 flex flex-col md:flex-row md:items-end justify-between gap-6 shrink-0">
        <div className="max-w-3xl">
          <h1 className="text-3xl font-serif font-semibold text-[#0b1c30] tracking-tight">Venues Directory</h1>
          <p className="text-sm text-slate-500 mt-2 leading-relaxed">
            Discover and track top-tier academic conferences and journals. Monitor deadlines, submission guidelines, and impact metrics.
          </p>
        </div>

        <div className="flex items-center gap-2 w-full md:w-auto mt-2">
          <div className="relative flex-1 md:w-64">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search venues, tags..."
              className="pl-9 pr-4 py-2 bg-white border border-[#c6c6cd] rounded-lg text-xs font-semibold focus:outline-none focus:border-[#006a61] w-full focus:ring-1 focus:ring-[#006a61] shadow-sm"
            />
          </div>

          {/* Mobile filter toggle */}
          <button
            onClick={() => setShowFilters(v => !v)}
            className={`lg:hidden relative flex items-center gap-1.5 px-3 py-2 rounded-lg border text-xs font-semibold transition-all shadow-sm shrink-0 ${
              showFilters || activeCount > 0
                ? 'bg-[#0b1c30] text-white border-[#0b1c30]'
                : 'bg-white text-slate-600 border-[#c6c6cd]'
            }`}
          >
            <SlidersHorizontal className="w-3.5 h-3.5" />
            <span>Filters</span>
            {activeCount > 0 && (
              <span className="absolute -top-1.5 -right-1.5 w-4 h-4 bg-[#006a61] text-white text-[9px] font-black rounded-full flex items-center justify-center">
                {activeCount}
              </span>
            )}
          </button>

          <button
            onClick={toggleSort}
            className="hidden md:flex items-center text-xs font-semibold text-slate-700 bg-white hover:bg-slate-50 border border-[#c6c6cd] rounded-lg px-3 py-2 shrink-0 transition-colors shadow-sm"
          >
            <SlidersHorizontal className="w-3.5 h-3.5 mr-2 text-slate-500" />
            <span>Sort: {sort === 'deadline_soonest' ? 'Deadline' : sort === 'acronym' ? 'Name' : 'Tier'}</span>
          </button>
        </div>
      </header>

      <div className="flex flex-col lg:flex-row gap-6 flex-1 items-start">
        {/* Mobile: collapsible filter panel */}
        <div className={`w-full lg:hidden ${showFilters ? 'block' : 'hidden'}`}>
          <FilterSidebar
            q={q} onQChange={setQ}
            typeFilter={typeFilter} onTypeChange={setTypeFilter}
            tierFilter={tierFilter} onTierChange={setTierFilter}
            areaFilter={areaFilter} onAreaChange={setAreaFilter}
            openOnly={openOnly} onOpenOnlyChange={setOpenOnly}
            sort={sort} onSortChange={setSort}
            areas={areas}
            activeCount={activeCount}
            onClear={clearAll}
          />
        </div>

        {/* Desktop: always-visible sidebar */}
        <div className="hidden lg:block">
          <FilterSidebar
            q={q} onQChange={setQ}
            typeFilter={typeFilter} onTypeChange={setTypeFilter}
            tierFilter={tierFilter} onTierChange={setTierFilter}
            areaFilter={areaFilter} onAreaChange={setAreaFilter}
            openOnly={openOnly} onOpenOnlyChange={setOpenOnly}
            sort={sort} onSortChange={setSort}
            areas={areas}
            activeCount={activeCount}
            onClear={clearAll}
          />
        </div>

        <div className="flex-1 space-y-6 w-full">
          {loading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
              {[1,2,3,4,5,6].map(i => <div key={i} className="h-[300px] bg-slate-100 rounded-xl animate-pulse" />)}
            </div>
          ) : venues.length === 0 ? (
            <div className="bg-white border border-[#c6c6cd] rounded-xl p-16 text-center text-slate-400 space-y-3">
              <AlertCircle className="w-10 h-10 mx-auto stroke-1 text-slate-400" />
              <p className="text-sm font-semibold">No academic venues found matching your filter combinations.</p>
              <button 
                onClick={clearAll}
                className="text-xs text-[#006a61] font-bold hover:underline"
              >
                Clear Filter Specs
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
              {venues.map((venue) => (
                <VenueCard key={venue.id} venue={venue} dbUserId={dbUserId} areaMap={areaMap} onFollowChange={handleFollowChange} />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default VenuesBrowse;
