import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  fetchAllVenues, fetchResearchAreas, toggleFollowVenue,
} from '../../services/venueService';
import { fetchRecommendedVenues } from '../../services/discoverService';
import type { Venue, ResearchArea, VenueFilters, VenueSort } from '../../types';
import type { DiscoverItem } from '../../types';
import { RecommendedSection } from '../shared/RecommendedSection';

interface VenuesBrowseProps {
  dbUserId: number | null;
  hasProfile?: boolean;
}

// ─── Rank badge ───────────────────────────────────────────────────────────────
const RankBadge: React.FC<{ rank: string | null }> = ({ rank }) => {
  if (!rank || rank === 'N/A') return null;
  const style =
    rank === 'A*' ? 'border-amber-400 text-amber-600 dark:text-amber-400 bg-amber-50 dark:bg-amber-900/20' :
    rank === 'A'  ? 'border-blue-400 text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-900/20' :
    rank === 'B'  ? 'border-slate-300 text-slate-600 bg-slate-50 dark:bg-neutral-800' :
                    'border-slate-200 text-slate-400 bg-slate-50 dark:bg-neutral-800';
  return (
    <span className={`text-[9px] font-black px-1.5 py-0.5 rounded border uppercase tracking-widest ${style}`}>
      {rank}
    </span>
  );
};

const AreaChip: React.FC<{ label: string }> = ({ label }) => (
  <span className="text-[9px] px-1.5 py-0.5 rounded bg-violet-50 dark:bg-violet-900/20 border border-violet-100 dark:border-violet-800 text-violet-600 dark:text-violet-400 font-semibold">
    {label}
  </span>
);

// ─── Venue card ───────────────────────────────────────────────────────────────
const VenueCard: React.FC<{
  venue: Venue;
  dbUserId: number | null;
  areaMap: Record<string, string>;
  onFollowChange: (id: string, following: boolean) => void;
}> = ({ venue, dbUserId, areaMap, onFollowChange }) => {
  const navigate = useNavigate();
  const [following, setFollowing] = useState(!!venue.is_following);
  const [loading, setLoading]     = useState(false);
  const [error, setError]         = useState<string | null>(null);

  const handleFollow = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!dbUserId) { setError('Log in to follow venues'); setTimeout(() => setError(null), 3000); return; }
    setLoading(true);
    try {
      const res = await toggleFollowVenue(venue.id, dbUserId);
      const isNow = res.action === 'followed';
      setFollowing(isNow);
      onFollowChange(venue.id, isNow);
    } catch { setError('Failed — try again'); setTimeout(() => setError(null), 3000); }
    finally   { setLoading(false); }
  };

  const deadline  = venue.next_deadline;
  const daysUntil = deadline
    ? Math.ceil((new Date(deadline).getTime() - Date.now()) / 86400000)
    : null;

  const displayAreas = (venue.area_slugs || []).slice(0, 3).map(s => areaMap[s]).filter(Boolean);

  return (
    <div
      onClick={() => navigate(`/venues/${venue.id}`)}
      className="group bg-white dark:bg-neutral-900 border border-slate-100 dark:border-neutral-800 rounded-2xl p-5 cursor-pointer hover:shadow-md hover:border-slate-200 dark:hover:border-neutral-700 transition-all duration-200 flex flex-col gap-3"
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex items-center gap-1.5 mb-1 flex-wrap">
            <span className={`text-[9px] px-1.5 py-0.5 rounded font-black uppercase tracking-widest border ${
              venue.type === 'conference'
                ? 'border-violet-200 text-violet-600 dark:text-violet-400 bg-violet-50 dark:bg-violet-900/20 dark:border-violet-800'
                : 'border-sky-200 text-sky-600 dark:text-sky-400 bg-sky-50 dark:bg-sky-900/20 dark:border-sky-800'
            }`}>{venue.type}</span>
            <RankBadge rank={venue.core_rank} />
            {venue.ccf_tier && venue.ccf_tier !== 'N/A' && (
              <span className="text-[9px] font-black px-1.5 py-0.5 rounded border border-emerald-200 text-emerald-700 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-900/20 uppercase tracking-widest">
                CCF {venue.ccf_tier}
              </span>
            )}
            {venue.open_submission && (
              <span className="text-[8px] font-black bg-emerald-600 text-white px-1.5 py-0.5 rounded uppercase tracking-widest">CFP Open</span>
            )}
            {venue.has_deadline_update && (
              <span className="text-[8px] font-black bg-amber-500 text-white px-1.5 py-0.5 rounded uppercase tracking-widest">Updated</span>
            )}
          </div>
          <h3 className="text-lg font-black text-black dark:text-white tracking-tight leading-tight group-hover:text-violet-600 dark:group-hover:text-violet-400 transition-colors">
            {venue.acronym}
          </h3>
          <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5 line-clamp-1">{venue.full_name}</p>
        </div>

        <div className="flex flex-col items-end gap-1.5 flex-shrink-0">
          <button
            onClick={handleFollow}
            disabled={loading}
            className={`text-[10px] font-black px-3 py-1.5 rounded-lg border transition-all uppercase tracking-widest disabled:opacity-60 ${
              following
                ? 'bg-black dark:bg-white text-white dark:text-black border-black dark:border-white'
                : 'bg-white dark:bg-neutral-800 text-slate-600 dark:text-slate-300 border-slate-200 dark:border-neutral-700 hover:border-violet-400 hover:text-violet-600'
            }`}
          >
            {loading
              ? <span className="w-2.5 h-2.5 border-2 border-current border-t-transparent rounded-full animate-spin inline-block" />
              : following ? '✓ Following' : '+ Follow'}
          </button>
          {error && <p className="text-[9px] text-red-500 font-semibold">⚠ {error}</p>}
        </div>
      </div>

      <div className="flex items-center gap-3 flex-wrap">
        {venue.h_index && (
          <span className="text-[11px] font-semibold text-slate-600 dark:text-slate-400">H-{venue.h_index}</span>
        )}
        {displayAreas.map(label => <AreaChip key={label} label={label} />)}
      </div>

      {deadline && daysUntil !== null && daysUntil > 0 && (
        <div className={`flex items-center gap-2 px-3 py-2 rounded-xl text-[11px] font-semibold ${
          daysUntil < 14
            ? 'bg-red-50 dark:bg-red-900/20 text-red-600 dark:text-red-400 border border-red-100 dark:border-red-800'
            : 'bg-emerald-50 dark:bg-emerald-900/20 text-emerald-700 dark:text-emerald-400 border border-emerald-100 dark:border-emerald-800'
        }`}>
          <span>{daysUntil < 14 ? '🔥' : '📅'}</span>
          <span>
            {daysUntil < 14 ? 'Deadline in ' : 'Submission deadline: '}
            <strong>{daysUntil} days</strong>
            {daysUntil >= 14 && ` · ${new Date(deadline).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}`}
          </span>
        </div>
      )}
      {deadline && daysUntil !== null && daysUntil <= 0 && (
        <div className="flex items-center gap-2 px-3 py-2 rounded-xl text-[11px] font-semibold bg-slate-50 dark:bg-neutral-800 text-slate-400 border border-slate-100 dark:border-neutral-700">
          <span>⏳</span>
          <span>Submissions closed for {venue.next_event_year}</span>
        </div>
      )}
      {venue.accepts_submissions_year_round && !deadline && (
        <div className="flex items-center gap-2 px-3 py-2 rounded-xl text-[11px] font-semibold bg-sky-50 dark:bg-sky-900/20 text-sky-700 dark:text-sky-400 border border-sky-100 dark:border-sky-800">
          <span>📖</span>
          <span>Accepts submissions year-round</span>
        </div>
      )}
    </div>
  );
};

// ─── Filter bar ───────────────────────────────────────────────────────────────
const TIERS = ['A*', 'A', 'B', 'C'];

const FilterBar: React.FC<{
  q: string; onQChange: (v: string) => void;
  typeFilter: '' | 'conference' | 'journal'; onTypeChange: (v: '' | 'conference' | 'journal') => void;
  tierFilter: string[]; onTierChange: (v: string[]) => void;
  areaFilter: string[]; onAreaChange: (v: string[]) => void;
  openOnly: boolean; onOpenOnlyChange: (v: boolean) => void;
  sort: VenueSort; onSortChange: (v: VenueSort) => void;
  areas: ResearchArea[];
}> = ({ q, onQChange, typeFilter, onTypeChange, tierFilter, onTierChange, areaFilter, onAreaChange, openOnly, onOpenOnlyChange, sort, onSortChange, areas }) => {
  const toggleTier = (t: string) =>
    onTierChange(tierFilter.includes(t) ? tierFilter.filter(x => x !== t) : [...tierFilter, t]);
  const toggleArea = (s: string) =>
    onAreaChange(areaFilter.includes(s) ? areaFilter.filter(x => x !== s) : [...areaFilter, s]);
  const activeCount = (typeFilter ? 1 : 0) + tierFilter.length + areaFilter.length + (openOnly ? 1 : 0);

  return (
    <div className="space-y-3">
      <div className="flex gap-3 flex-wrap">
        <div className="relative flex-1 min-w-0">
          <svg className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
          <input value={q} onChange={e => onQChange(e.target.value)} placeholder="Search venues, fields…"
            className="w-full pl-9 pr-4 py-2.5 text-sm bg-white dark:bg-neutral-900 border border-slate-200 dark:border-neutral-700 rounded-xl focus:outline-none focus:border-violet-400 dark:focus:border-violet-500 transition-colors text-slate-900 dark:text-slate-100 placeholder-slate-400" />
        </div>
        <select value={sort} onChange={e => onSortChange(e.target.value as VenueSort)}
          className="text-[11px] font-black uppercase tracking-widest px-3 py-2 rounded-xl bg-white dark:bg-neutral-900 border border-slate-200 dark:border-neutral-700 text-slate-600 dark:text-slate-300 focus:outline-none focus:border-violet-400">
          <option value="acronym">A – Z</option>
          <option value="tier">By Tier</option>
          <option value="deadline_soonest">Earliest Deadline</option>
          <option value="recently_updated">Recently Updated</option>
        </select>
      </div>

      <div className="flex gap-1 bg-slate-100 dark:bg-neutral-900 p-1 rounded-xl w-fit">
        {(['', 'conference', 'journal'] as const).map(f => (
          <button key={f || 'all'} onClick={() => onTypeChange(f)}
            className={`px-3 py-1.5 rounded-lg text-[11px] font-black uppercase tracking-widest transition-all ${
              typeFilter === f ? 'bg-white dark:bg-black text-black dark:text-white shadow-sm' : 'text-slate-400 hover:text-slate-600'
            }`}>{f || 'All'}</button>
        ))}
      </div>

      <div className="flex flex-wrap gap-2 items-center">
        <span className="text-[10px] font-black uppercase tracking-widest text-slate-400">CORE:</span>
        {TIERS.map(t => (
          <button key={t} onClick={() => toggleTier(t)}
            className={`text-[10px] font-black px-2.5 py-1 rounded-lg border uppercase tracking-widest transition-all ${
              tierFilter.includes(t) ? 'bg-amber-500 text-white border-amber-500' : 'bg-white dark:bg-neutral-900 text-slate-500 border-slate-200 dark:border-neutral-700 hover:border-amber-300'
            }`}>{t}</button>
        ))}
        <button onClick={() => onOpenOnlyChange(!openOnly)}
          className={`text-[10px] font-black px-2.5 py-1 rounded-lg border uppercase tracking-widest transition-all ml-1 ${
            openOnly ? 'bg-emerald-600 text-white border-emerald-600' : 'bg-white dark:bg-neutral-900 text-slate-500 border-slate-200 dark:border-neutral-700 hover:border-emerald-400'
          }`}>CFP Open</button>
        {activeCount > 0 && (
          <button onClick={() => { onTypeChange(''); onTierChange([]); onAreaChange([]); onOpenOnlyChange(false); }}
            className="text-[10px] font-semibold text-slate-400 hover:text-slate-600 transition-colors ml-1">
            Clear ({activeCount})
          </button>
        )}
      </div>

      {areas.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {areas.map(ra => (
            <button key={ra.slug} onClick={() => toggleArea(ra.slug)}
              className={`text-[10px] font-semibold px-2.5 py-1 rounded-lg border transition-all ${
                areaFilter.includes(ra.slug) ? 'bg-violet-600 text-white border-violet-600' : 'bg-white dark:bg-neutral-900 text-slate-500 dark:text-slate-400 border-slate-200 dark:border-neutral-700 hover:border-violet-300 hover:text-violet-600'
              }`}>{ra.label}</button>
          ))}
        </div>
      )}
    </div>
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

  // Load recommendations if profile exists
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
      load({ type: typeFilter || null, core_tier: tierFilter.length ? tierFilter : undefined, area_slug: areaFilter.length ? areaFilter : undefined, q: q || undefined, open_submission: openOnly || null, sort });
    }, q ? 300 : 0);
    return () => { if (debounceRef.current) clearTimeout(debounceRef.current); };
  }, [q, typeFilter, tierFilter, areaFilter, openOnly, sort, load]);

  const handleFollowChange = (id: string, following: boolean) => {
    setVenues(prev => prev.map(v => v.id === id ? { ...v, is_following: following } : v));
  };

  const conferences = venues.filter(v => v.type === 'conference');
  const journals    = venues.filter(v => v.type === 'journal');

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-black text-black dark:text-white tracking-tight">Venues</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Follow conferences and journals to track deadlines and new publications.
        </p>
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
      <FilterBar q={q} onQChange={setQ} typeFilter={typeFilter} onTypeChange={setTypeFilter}
        tierFilter={tierFilter} onTierChange={setTierFilter} areaFilter={areaFilter} onAreaChange={setAreaFilter}
        openOnly={openOnly} onOpenOnlyChange={setOpenOnly} sort={sort} onSortChange={setSort} areas={areas} />

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {[1,2,3,4,5,6].map(i => <div key={i} className="h-36 bg-slate-100 dark:bg-neutral-900 rounded-2xl animate-pulse" />)}
        </div>
      ) : venues.length === 0 ? (
        <div className="text-center py-16 text-slate-400">
          <p className="text-4xl mb-3">🔭</p>
          <p className="font-medium">No venues found</p>
          <p className="text-sm mt-1">Try adjusting the filters above.</p>
        </div>
      ) : (
        <div className="space-y-8">
          {(typeFilter === '' || typeFilter === 'conference') && conferences.length > 0 && (
            <div>
              <div className="flex items-center gap-3 mb-4">
                <span className="w-2 h-2 rounded-full bg-violet-500" />
                <h3 className="text-[11px] font-black uppercase tracking-widest text-slate-400">Conferences ({conferences.length})</h3>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {conferences.map(v => <VenueCard key={v.id} venue={v} dbUserId={dbUserId} areaMap={areaMap} onFollowChange={handleFollowChange} />)}
              </div>
            </div>
          )}
          {(typeFilter === '' || typeFilter === 'journal') && journals.length > 0 && (
            <div>
              <div className="flex items-center gap-3 mb-4">
                <span className="w-2 h-2 rounded-full bg-sky-500" />
                <h3 className="text-[11px] font-black uppercase tracking-widest text-slate-400">Journals ({journals.length})</h3>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {journals.map(v => <VenueCard key={v.id} venue={v} dbUserId={dbUserId} areaMap={areaMap} onFollowChange={handleFollowChange} />)}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default VenuesBrowse;
