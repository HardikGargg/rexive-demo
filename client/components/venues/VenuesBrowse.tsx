import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  fetchAllVenues, fetchResearchAreas, toggleFollowVenue,
} from '../../services/venueService';
import { fetchRecommendedVenues } from '../../services/discoverService';
import type { Venue, ResearchArea, VenueFilters, VenueSort } from '../../types';
import type { DiscoverItem } from '../../types';
import { RecommendedSection } from '../shared/RecommendedSection';
import {
  Search,
  MapPin,
  Calendar,
  Bookmark,
  SlidersHorizontal,
  ArrowUpDown,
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
  const [error,     setError]     = useState<string | null>(null);

  const handleFollow = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!dbUserId) { setError('Log in to follow venues'); setTimeout(() => setError(null), 3000); return; }
    setLoading(true);
    try {
      const res  = await toggleFollowVenue(venue.id, dbUserId);
      const isNow = res.action === 'followed';
      setFollowing(isNow);
      onFollowChange(venue.id, isNow);
    } catch { setError('Failed — try again'); setTimeout(() => setError(null), 3000); }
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
      className="bg-white border border-[#c6c6cd] hover:border-[#006a61]/60 transition-all duration-300 p-5 rounded-xl flex flex-col justify-between hover:shadow-md relative group cursor-pointer"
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
        title={following ? 'Unfollow' : 'Follow venue'}
      >
        <Bookmark className={`w-4 h-4 ${following ? 'fill-[#006a61]' : ''}`} />
      </button>
      {error && <p className="absolute top-10 right-4 text-[9px] text-red-500 font-semibold z-10">⚠ {error}</p>}

      <div>
        {/* Badges */}
        <div className="flex flex-wrap items-center gap-2 mb-3">
          <span className={`px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-wide border ${
            venue.type === 'conference'
              ? 'bg-[#e5eeff] text-[#0b1c30] border-[#d3e4fe]'
              : 'bg-emerald-50 text-emerald-800 border-emerald-100'
          }`}>
            {venue.acronym} · {venue.type}
          </span>
          <RankBadge rank={venue.core_rank} />
          {venue.ccf_tier && venue.ccf_tier !== 'N/A' && (
            <span className="text-[9px] font-bold px-1.5 py-0.5 rounded border border-emerald-200 text-emerald-700 bg-emerald-50 uppercase tracking-widest">
              CCF {venue.ccf_tier}
            </span>
          )}
          {venue.open_submission && (
            <span className="text-[8px] font-bold bg-emerald-600 text-white px-1.5 py-0.5 rounded uppercase tracking-widest">CFP Open</span>
          )}
          {venue.has_deadline_update && (
            <span className="text-[8px] font-bold bg-amber-500 text-white px-1.5 py-0.5 rounded uppercase tracking-widest">Updated</span>
          )}
        </div>

        {/* Name */}
        <h3 className="text-[15px] font-serif font-bold text-[#0b1c30] leading-tight line-clamp-2 group-hover:text-[#006a61] transition-colors mb-1">
          {venue.full_name}
        </h3>

        {/* Research areas */}
        {displayAreas.length > 0 && (
          <div className="flex flex-wrap gap-1 mt-1">
            {displayAreas.map(label => (
              <span key={label} className="text-[9px] px-1.5 py-0.5 rounded bg-[#e5eeff] border border-[#d3e4fe] text-[#0b1c30] font-semibold">
                {label}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Deadline bar */}
      {deadline && daysUntil !== null && daysUntil > 0 && (
        <div className={`mt-4 flex items-center gap-2 px-3 py-2 rounded-lg text-[11px] font-semibold ${
          hasClosingSoon
            ? 'bg-rose-50 text-rose-600 border border-rose-100'
            : 'bg-[#e5eeff] text-[#006a61] border border-[#d3e4fe]'
        }`}>
          <span>{hasClosingSoon ? '🔥' : '📅'}</span>
          <span>
            {hasClosingSoon ? 'Deadline in ' : 'Submission deadline: '}
            <strong>{daysUntil} days</strong>
            {daysUntil >= 14 && ` · ${new Date(deadline).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}`}
          </span>
        </div>
      )}
      {deadline && daysUntil !== null && daysUntil <= 0 && (
        <div className="mt-4 flex items-center gap-2 px-3 py-2 rounded-lg text-[11px] font-semibold bg-slate-50 text-slate-400 border border-slate-100">
          <span>⏳</span>
          <span>Submissions closed for {venue.next_event_year}</span>
        </div>
      )}
      {venue.accepts_submissions_year_round && !deadline && (
        <div className="mt-4 flex items-center gap-2 px-3 py-2 rounded-lg text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-100">
          <span>📖</span>
          <span>Accepts submissions year-round</span>
        </div>
      )}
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
  const [sortOpen, setSortOpen]   = useState(false);

  const toggleTier = (t: string) =>
    onTierChange(tierFilter.includes(t) ? tierFilter.filter(x => x !== t) : [...tierFilter, t]);
  const toggleArea = (s: string) =>
    onAreaChange(areaFilter.includes(s) ? areaFilter.filter(x => x !== s) : [...areaFilter, s]);

  return (
    <aside className="w-full lg:w-64 shrink-0 bg-white border border-[#c6c6cd] rounded-xl p-5 shadow-sm space-y-5">
      {/* Header */}
      <div className="flex items-center justify-between pb-3 border-b border-slate-100">
        <span className="text-[11px] font-bold tracking-wider text-slate-400 uppercase">Filters</span>
        {activeCount > 0 && (
          <button onClick={onClear} className="text-xs font-bold text-[#006a61] hover:text-teal-700 transition-colors">
            Clear All ({activeCount})
          </button>
        )}
      </div>

      {/* Type */}
      <div className="space-y-3">
        <button onClick={() => setTypeOpen(!typeOpen)} className="w-full flex justify-between items-center text-left">
          <span className="text-xs font-bold text-[#0b1c30]">Venue Type</span>
          {typeOpen ? <ChevronUp className="w-3.5 h-3.5 text-slate-400" /> : <ChevronDown className="w-3.5 h-3.5 text-slate-400" />}
        </button>
        {typeOpen && (
          <div className="flex gap-1 bg-slate-100 p-1 rounded-lg">
            {(['', 'conference', 'journal'] as const).map(f => (
              <button key={f || 'all'} onClick={() => onTypeChange(f)}
                className={`flex-1 px-2 py-1.5 rounded text-[10px] font-bold uppercase tracking-wider transition-all ${
                  typeFilter === f ? 'bg-white text-[#0b1c30] shadow-sm' : 'text-slate-400 hover:text-slate-600'
                }`}>
                {f || 'All'}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* CORE Tier */}
      <div className="space-y-3 pt-3 border-t border-slate-100">
        <button onClick={() => setTierOpen(!tierOpen)} className="w-full flex justify-between items-center text-left">
          <span className="text-xs font-bold text-[#0b1c30]">CORE Rank</span>
          {tierOpen ? <ChevronUp className="w-3.5 h-3.5 text-slate-400" /> : <ChevronDown className="w-3.5 h-3.5 text-slate-400" />}
        </button>
        {tierOpen && (
          <div className="flex flex-wrap gap-1.5">
            {TIERS.map(t => (
              <button key={t} onClick={() => toggleTier(t)}
                className={`text-[10px] font-bold px-2.5 py-1 rounded-lg border uppercase tracking-wider transition-all ${
                  tierFilter.includes(t) ? 'bg-amber-500 text-white border-amber-500' : 'bg-white text-slate-500 border-slate-200 hover:border-amber-300'
                }`}>
                {t}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* CFP Open toggle */}
      <div className="pt-3 border-t border-slate-100">
        <label className="flex items-center space-x-2.5 text-xs text-slate-600 font-medium cursor-pointer select-none hover:text-[#0b1c30] transition-colors">
          <input
            type="checkbox"
            checked={openOnly}
            onChange={e => onOpenOnlyChange(e.target.checked)}
            className="rounded border-[#c6c6cd] w-3.5 h-3.5 cursor-pointer accent-[#006a61]"
          />
          <span>CFP Open Only</span>
        </label>
      </div>

      {/* Research Areas */}
      {areas.length > 0 && (
        <div className="space-y-3 pt-3 border-t border-slate-100">
          <button onClick={() => setAreaOpen(!areaOpen)} className="w-full flex justify-between items-center text-left">
            <span className="text-xs font-bold text-[#0b1c30]">Research Areas</span>
            {areaOpen ? <ChevronUp className="w-3.5 h-3.5 text-slate-400" /> : <ChevronDown className="w-3.5 h-3.5 text-slate-400" />}
          </button>
          {areaOpen && (
            <div className="flex flex-wrap gap-1.5">
              {areas.map(ra => (
                <button key={ra.slug} onClick={() => toggleArea(ra.slug)}
                  className={`text-[10px] font-semibold px-2 py-1 rounded-lg border transition-all ${
                    areaFilter.includes(ra.slug) ? 'bg-[#006a61] text-white border-[#006a61]' : 'bg-white text-slate-500 border-slate-200 hover:border-[#006a61]/40 hover:text-[#006a61]'
                  }`}>
                  {ra.label}
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Sort */}
      <div className="space-y-3 pt-3 border-t border-slate-100">
        <button onClick={() => setSortOpen(!sortOpen)} className="w-full flex justify-between items-center text-left">
          <span className="text-xs font-bold text-[#0b1c30]">Sort By</span>
          {sortOpen ? <ChevronUp className="w-3.5 h-3.5 text-slate-400" /> : <ChevronDown className="w-3.5 h-3.5 text-slate-400" />}
        </button>
        {sortOpen && (
          <div className="space-y-1">
            {[
              { value: 'acronym',          label: 'Name (A–Z)' },
              { value: 'tier',             label: 'By Tier' },
              { value: 'deadline_soonest', label: 'Earliest Deadline' },
              { value: 'recently_updated', label: 'Recently Updated' },
            ].map(opt => (
              <label key={opt.value} className="flex items-center space-x-2.5 text-xs text-slate-600 font-medium cursor-pointer select-none hover:text-[#0b1c30] transition-colors">
                <input
                  type="radio"
                  name="sort"
                  checked={sort === opt.value}
                  onChange={() => onSortChange(opt.value as VenueSort)}
                  className="accent-[#006a61] cursor-pointer"
                />
                <span>{opt.label}</span>
              </label>
            ))}
          </div>
        )}
      </div>
    </aside>
  );
};

// ─── Main ─────────────────────────────────────────────────────────────────────
const VenuesBrowse: React.FC<VenuesBrowseProps> = ({ dbUserId, hasProfile = false }) => {
  const [venues,      setVenues]      = useState<Venue[]>([]);
  const [areas,       setAreas]       = useState<ResearchArea[]>([]);
  const [loading,     setLoading]     = useState(true);
  const [recommended, setRecommended] = useState<DiscoverItem[]>([]);
  const [recLoading,  setRecLoading]  = useState(false);

  const [q,          setQ]          = useState('');
  const [typeFilter, setTypeFilter] = useState<'' | 'conference' | 'journal'>('');
  const [tierFilter, setTierFilter] = useState<string[]>([]);
  const [areaFilter, setAreaFilter] = useState<string[]>([]);
  const [openOnly,   setOpenOnly]   = useState(false);
  const [sort,       setSort]       = useState<VenueSort>('acronym');

  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const areaMap: Record<string, string> = {};
  areas.forEach(a => { areaMap[a.slug] = a.label; });

  const load = useCallback(async (filters: VenueFilters) => {
    setLoading(true);
    try {
      const data = await fetchAllVenues(filters);
      setVenues(data);
    } catch (e) { console.error('VenuesBrowse load error:', e); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => {
    fetchResearchAreas().then(setAreas).catch(console.error);
  }, []);

  useEffect(() => {
    if (!hasProfile) return;
    setRecLoading(true);
    fetchRecommendedVenues(12, 0.15)
      .then(setRecommended)
      .catch(console.error)
      .finally(() => setRecLoading(false));
  }, [hasProfile]);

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

  const clearAll = () => { setTypeFilter(''); setTierFilter([]); setAreaFilter([]); setOpenOnly(false); };
  const activeCount = (typeFilter ? 1 : 0) + tierFilter.length + areaFilter.length + (openOnly ? 1 : 0);

  const conferences = venues.filter(v => v.type === 'conference');
  const journals    = venues.filter(v => v.type === 'journal');

  return (
    <div className="space-y-8">
      {/* Header */}
      <header className="pb-6 border-b border-slate-200 flex flex-col md:flex-row md:items-end justify-between gap-6">
        <div>
          <h1 className="text-3xl font-serif font-semibold text-[#0b1c30] tracking-tight">Venues Directory</h1>
          <p className="text-sm text-slate-500 mt-2 leading-relaxed">
            Discover and track top-tier academic conferences and journals. Monitor deadlines, submission guidelines, and impact metrics.
          </p>
        </div>

        <div className="flex items-center gap-3 w-full md:w-auto">
          <div className="relative w-full md:w-64">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={q}
              onChange={e => setQ(e.target.value)}
              placeholder="Search venues, fields…"
              className="w-full pl-9 pr-4 py-2 bg-white border border-[#c6c6cd] rounded-lg text-xs font-semibold focus:outline-none focus:border-[#006a61] w-full focus:ring-1 focus:ring-[#006a61] shadow-sm"
            />
          </div>
        </div>
      </header>

      {/* Recommended strip */}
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

      {/* Layout: sidebar + grid */}
      <div className="flex flex-col lg:flex-row gap-8 items-start">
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

        <div className="flex-1 space-y-8 w-full">
          {loading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
              {[1,2,3,4,5,6].map(i => <div key={i} className="h-48 bg-slate-100 rounded-xl animate-pulse" />)}
            </div>
          ) : venues.length === 0 ? (
            <div className="bg-white border border-[#c6c6cd] rounded-xl p-16 text-center text-slate-400 space-y-3">
              <AlertCircle className="w-10 h-10 mx-auto stroke-1 text-slate-400" />
              <p className="text-sm font-semibold">No venues found matching your filters.</p>
              <button onClick={clearAll} className="text-xs text-[#006a61] font-bold hover:underline">
                Clear Filters
              </button>
            </div>
          ) : (
            <div className="space-y-8">
              {(typeFilter === '' || typeFilter === 'conference') && conferences.length > 0 && (
                <div>
                  <div className="flex items-center gap-3 mb-4">
                    <span className="w-2 h-2 rounded-full bg-[#006a61]" />
                    <h3 className="text-[11px] font-bold uppercase tracking-widest text-slate-400">
                      Conferences ({conferences.length})
                    </h3>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
                    {conferences.map(v => (
                      <VenueCard key={v.id} venue={v} dbUserId={dbUserId} areaMap={areaMap} onFollowChange={handleFollowChange} />
                    ))}
                  </div>
                </div>
              )}
              {(typeFilter === '' || typeFilter === 'journal') && journals.length > 0 && (
                <div>
                  <div className="flex items-center gap-3 mb-4">
                    <span className="w-2 h-2 rounded-full bg-sky-500" />
                    <h3 className="text-[11px] font-bold uppercase tracking-widest text-slate-400">
                      Journals ({journals.length})
                    </h3>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
                    {journals.map(v => (
                      <VenueCard key={v.id} venue={v} dbUserId={dbUserId} areaMap={areaMap} onFollowChange={handleFollowChange} />
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default VenuesBrowse;
