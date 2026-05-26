import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  fetchVenueDetail, fetchVenuePapers, fetchVenuePaperYears,
  fetchVenueRelatedPapers, toggleFollowVenue,
} from '../../services/venueService';
import type { Venue, VenueEvent, VenuePapersPage, VenuePaper, PaperSort } from '../../types';

interface VenueDashboardProps {
  venueId: string;
  dbUserId: number | null;
}

// ─── Countdown timer ──────────────────────────────────────────────────────────
const CountdownTimer: React.FC<{ deadline: string }> = ({ deadline }) => {
  const [time, setTime] = useState({ d: 0, h: 0, m: 0, s: 0 });
  const [expired, setExpired] = useState(false);

  useEffect(() => {
    const calc = () => {
      const diff = new Date(deadline).getTime() - Date.now();
      if (diff <= 0) { setExpired(true); return; }
      setTime({ d: Math.floor(diff / 86400000), h: Math.floor((diff % 86400000) / 3600000), m: Math.floor((diff % 3600000) / 60000), s: Math.floor((diff % 60000) / 1000) });
    };
    calc();
    const t = setInterval(calc, 1000);
    return () => clearInterval(t);
  }, [deadline]);

  if (expired) return <div className="text-center text-slate-400 text-sm font-medium py-4">Submission window has closed</div>;

  return (
    <div className="flex items-center justify-center gap-3 py-2">
      {[{ label: 'Days', val: time.d }, { label: 'Hours', val: time.h }, { label: 'Mins', val: time.m }, { label: 'Secs', val: time.s }].map(({ label, val }, i) => (
        <React.Fragment key={label}>
          <div className="flex flex-col items-center">
            <div className="w-14 h-14 bg-black dark:bg-white rounded-xl flex items-center justify-center shadow-lg">
              <span className="text-2xl font-black tabular-nums text-white dark:text-black">{String(val).padStart(2, '0')}</span>
            </div>
            <span className="text-[9px] font-black uppercase tracking-widest text-slate-400 mt-1.5">{label}</span>
          </div>
          {i < 3 && <span className="text-2xl font-black text-slate-300 dark:text-slate-700 pb-4">:</span>}
        </React.Fragment>
      ))}
    </div>
  );
};

// ─── Event timeline ───────────────────────────────────────────────────────────
const EventTimeline: React.FC<{ event: VenueEvent }> = ({ event }) => {
  const milestones = [
    { label: 'Submission Deadline',       date: event.submission_deadline, color: 'bg-red-500' },
    { label: 'Notification',              date: event.notification_date,   color: 'bg-amber-500' },
    { label: 'Conference / Publication',  date: event.conference_date,     color: 'bg-emerald-500' },
  ].filter(m => m.date);

  if (!milestones.length) return null;
  return (
    <div className="relative">
      <div className="absolute left-3 top-3 bottom-3 w-px bg-slate-100 dark:bg-neutral-800" />
      <div className="space-y-4">
        {milestones.map(({ label, date, color }) => {
          const d = new Date(date!);
          const isPast = d < new Date();
          return (
            <div key={label} className="flex items-start gap-4 relative">
              <div className={`w-6 h-6 rounded-full flex-shrink-0 flex items-center justify-center mt-0.5 z-10 ${isPast ? 'bg-slate-200 dark:bg-neutral-700' : color}`}>
                {isPast
                  ? <svg className="w-3 h-3 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" /></svg>
                  : <div className="w-2 h-2 rounded-full bg-white" />}
              </div>
              <div className="flex-1 pb-2">
                <p className={`text-[11px] font-black uppercase tracking-wider ${isPast ? 'text-slate-400 dark:text-slate-600' : 'text-slate-700 dark:text-slate-300'}`}>{label}</p>
                <p className="text-[13px] font-semibold text-slate-800 dark:text-slate-200 mt-0.5">
                  {d.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' })}
                </p>
                {event.location && label.includes('Conference') && (
                  <p className="text-[11px] text-slate-500 mt-0.5 flex items-center gap-1">
                    <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" /></svg>
                    {event.location}
                  </p>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

// ─── Paper row ────────────────────────────────────────────────────────────────
const PaperRow: React.FC<{ paper: VenuePaper }> = ({ paper }) => (
  <div className="flex flex-col gap-1 p-4 bg-white dark:bg-neutral-900 rounded-xl border border-slate-100 dark:border-neutral-800 hover:border-slate-200 dark:hover:border-neutral-700 transition-colors">
    <div className="flex items-start justify-between gap-3">
      <h4 className="text-sm font-semibold text-slate-800 dark:text-slate-200 leading-snug">{paper.title}</h4>
      <div className="flex items-center gap-2 flex-shrink-0">
        {paper.pub_year && <span className="text-[10px] font-bold text-slate-400">{paper.pub_year}</span>}
        {paper.pdf_link && (
          <a href={paper.pdf_link} target="_blank" rel="noopener noreferrer"
            onClick={e => e.stopPropagation()}
            className="text-[9px] font-black px-2 py-1 rounded bg-violet-50 dark:bg-violet-900/20 border border-violet-100 dark:border-violet-800 text-violet-600 dark:text-violet-400 uppercase tracking-widest hover:bg-violet-100 transition-colors">
            PDF
          </a>
        )}
      </div>
    </div>
    {paper.abstract && (
      <p className="text-[11px] text-slate-500 dark:text-slate-400 line-clamp-2 leading-relaxed">{paper.abstract}</p>
    )}
    {paper.citation_count !== null && (
      <p className="text-[10px] text-slate-400 font-semibold">{paper.citation_count} citations</p>
    )}
  </div>
);

// ─── Main ─────────────────────────────────────────────────────────────────────
const VenueDashboard: React.FC<VenueDashboardProps> = ({ venueId, dbUserId }) => {
  const navigate = useNavigate();
  const [venue,         setVenue]         = useState<Venue | null>(null);
  const [loading,       setLoading]       = useState(true);
  const [followLoading, setFollowLoading] = useState(false);
  const [followError,   setFollowError]   = useState<string | null>(null);
  const [activeTab,     setActiveTab]     = useState<'overview' | 'papers' | 'related'>('overview');

  const [papersPage,     setPapersPage]     = useState<VenuePapersPage | null>(null);
  const [papersLoading,  setPapersLoading]  = useState(false);
  const [yearFrom,       setYearFrom]       = useState<number | null>(null);
  const [yearTo,         setYearTo]         = useState<number | null>(null);
  const [paperSort,      setPaperSort]      = useState<PaperSort>('pub_date_desc');
  const [currentPage,    setCurrentPage]    = useState(1);
  const [availableYears, setAvailableYears] = useState<number[]>([]);
  const [relatedPapers,  setRelatedPapers]  = useState<VenuePaper[]>([]);
  const [relatedLoading, setRelatedLoading] = useState(false);

  const loadVenue = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetchVenueDetail(venueId, dbUserId ?? undefined);
      setVenue(data);
    } catch (e) { console.error('Venue load error:', e); }
    finally { setLoading(false); }
  }, [venueId, dbUserId]);

  useEffect(() => { loadVenue(); }, [loadVenue]);
  useEffect(() => { fetchVenuePaperYears(venueId).then(setAvailableYears).catch(console.error); }, [venueId]);

  const loadPapers = useCallback(async () => {
    setPapersLoading(true);
    try {
      const data = await fetchVenuePapers(venueId, { year_from: yearFrom, year_to: yearTo, sort: paperSort, page: currentPage, page_size: 20 });
      setPapersPage(data);
    } catch (e) { console.error('Papers load error:', e); }
    finally { setPapersLoading(false); }
  }, [venueId, yearFrom, yearTo, paperSort, currentPage]);

  useEffect(() => { if (activeTab === 'papers') loadPapers(); }, [activeTab, loadPapers]);
  useEffect(() => { setCurrentPage(1); }, [yearFrom, yearTo, paperSort]);

  useEffect(() => {
    if (activeTab === 'related' && relatedPapers.length === 0) {
      setRelatedLoading(true);
      fetchVenueRelatedPapers(venueId, 15).then(setRelatedPapers).catch(console.error).finally(() => setRelatedLoading(false));
    }
  }, [activeTab, venueId, relatedPapers.length]);

  const handleFollowToggle = async () => {
    if (!venue) return;
    if (!dbUserId) { setFollowError('Log in to follow venues'); setTimeout(() => setFollowError(null), 3000); return; }
    setFollowLoading(true);
    try {
      const result = await toggleFollowVenue(venueId, dbUserId);
      setVenue(prev => prev ? { ...prev, is_following: result.action === 'followed' } : prev);
    } catch { setFollowError('Failed — try again'); setTimeout(() => setFollowError(null), 4000); }
    finally { setFollowLoading(false); }
  };

  if (loading) return (
    <div className="flex flex-col items-center justify-center py-24 gap-4">
      <div className="w-8 h-8 border-2 border-slate-200 dark:border-neutral-700 border-t-violet-500 rounded-full animate-spin" />
      <p className="text-xs text-slate-400 uppercase tracking-widest">Loading Venue</p>
    </div>
  );

  if (!venue) return (
    <div className="text-center py-16 text-slate-500">
      <p>Venue not found.</p>
      <button onClick={() => navigate('/venues')} className="mt-4 text-sm underline">← Go back</button>
    </div>
  );

  const nextEvent   = venue.next_event;
  const papersTotal = venue.papers_total ?? 0;
  const coreColor   = venue.core_rank === 'A*' ? 'text-amber-500' : venue.core_rank === 'A' ? 'text-blue-500' : 'text-slate-500';

  return (
    <div className="space-y-6 pb-12">
      {/* Hero */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-slate-900 via-violet-950 to-slate-900 dark:from-black dark:via-violet-950/30 dark:to-black p-8 text-white shadow-lg">
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <div className="absolute -top-12 -right-12 w-48 h-48 bg-violet-500/20 rounded-full blur-3xl" />
          <div className="absolute -bottom-8 -left-8 w-32 h-32 bg-indigo-500/20 rounded-full blur-2xl" />
        </div>
        <div className="relative z-10">
          <div className="flex items-center gap-3 mb-4">
            <button onClick={() => navigate('/venues')} className="text-white/50 hover:text-white transition-colors text-xs flex items-center gap-1">
              <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M15 19l-7-7 7-7" /></svg>
              Venues
            </button>
            <span className="text-white/30">/</span>
            <span className={`text-[9px] px-2 py-1 rounded border font-black uppercase tracking-widest ${venue.type === 'conference' ? 'border-violet-400/40 text-violet-300 bg-violet-500/10' : 'border-sky-400/40 text-sky-300 bg-sky-500/10'}`}>
              {venue.type}
            </span>
          </div>
          <div className="flex items-start justify-between gap-4">
            <div>
              <h1 className="text-5xl font-black tracking-tighter text-white leading-none mb-2">{venue.acronym}</h1>
              <p className="text-white/60 text-sm font-medium leading-snug max-w-md">{venue.full_name}</p>
              {(venue.research_areas || []).length > 0 && (
                <div className="flex flex-wrap gap-1.5 mt-2">
                  {venue.research_areas!.map(ra => (
                    <span key={ra.slug} className="text-[9px] font-semibold px-2 py-0.5 rounded bg-white/10 text-white/70 border border-white/10">{ra.label}</span>
                  ))}
                </div>
              )}
            </div>
            <div className="flex flex-col items-end gap-2 flex-shrink-0">
              <button onClick={handleFollowToggle} disabled={followLoading}
                className={`px-5 py-2.5 rounded-xl text-[11px] font-black uppercase tracking-widest transition-all border ${
                  venue.is_following ? 'bg-white/10 border-white/20 text-white hover:bg-red-500/20 hover:border-red-400/40 hover:text-red-300' : 'bg-white text-black border-white hover:bg-white/90'
                } disabled:opacity-60`}>
                {followLoading ? <span className="flex items-center gap-1.5"><span className="w-3 h-3 border-2 border-current border-t-transparent rounded-full animate-spin" />…</span> : venue.is_following ? '✓ Following' : '+ Follow'}
              </button>
              {followError && <p className="text-[10px] text-red-300 font-semibold">⚠ {followError}</p>}
            </div>
          </div>
          <div className="flex items-center gap-6 mt-6 pt-6 border-t border-white/10 flex-wrap">
            {venue.core_rank && <div><p className="text-[9px] font-bold uppercase tracking-widest text-white/40">CORE Rank</p><p className={`text-lg font-black ${coreColor}`}>{venue.core_rank}</p></div>}
            {venue.ccf_tier && venue.ccf_tier !== 'N/A' && <div><p className="text-[9px] font-bold uppercase tracking-widest text-white/40">CCF Tier</p><p className="text-lg font-black text-emerald-400">CCF {venue.ccf_tier}</p></div>}
            {venue.h_index && <div><p className="text-[9px] font-bold uppercase tracking-widest text-white/40">H-Index</p><p className="text-lg font-black text-white">{venue.h_index}</p></div>}
            {papersTotal > 0 && <div><p className="text-[9px] font-bold uppercase tracking-widest text-white/40">Papers</p><p className="text-lg font-black text-white">{papersTotal}</p></div>}
            {venue.website && <a href={venue.website} target="_blank" rel="noopener noreferrer" className="text-[10px] font-black text-white/50 hover:text-white transition-colors uppercase tracking-widest flex items-center gap-1">Website ↗</a>}
          </div>
        </div>
      </div>

      {/* Tab bar */}
      <div className="flex gap-1 bg-slate-100 dark:bg-neutral-900 p-1 rounded-xl">
        {(['overview', 'papers', 'related'] as const).map(tab => (
          <button key={tab} onClick={() => setActiveTab(tab)}
            className={`flex-1 py-2 rounded-lg text-[11px] font-black uppercase tracking-widest transition-all ${activeTab === tab ? 'bg-white dark:bg-black text-black dark:text-white shadow-sm' : 'text-slate-400 hover:text-slate-600 dark:hover:text-slate-300'}`}>
            {tab === 'overview' ? '📅 Deadlines & Info' : tab === 'papers' ? `📄 Papers${papersTotal > 0 ? ` (${papersTotal})` : ''}` : '🔗 Related'}
          </button>
        ))}
      </div>

      {/* Overview tab */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          {venue.has_deadline_update && (venue.recent_updates?.length ?? 0) > 0 && (
            <div className="bg-amber-50 dark:bg-amber-900/20 rounded-2xl border border-amber-100 dark:border-amber-800/40 p-5">
              <div className="flex items-center gap-2 mb-3">
                <span className="text-[10px] font-black uppercase tracking-widest text-amber-700 dark:text-amber-400">Deadline updated recently</span>
              </div>
              <div className="space-y-2">
                {(venue.recent_updates ?? []).slice(0, 3).map(u => (
                  <p key={u.id} className="text-[12px] text-amber-900 dark:text-amber-200">
                    {u.year ? `${u.year}: ` : ''}
                    {u.field.replace(/_/g, ' ')} changed
                    {u.new_value ? ` → ${new Date(u.new_value).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}` : ''}
                  </p>
                ))}
              </div>
            </div>
          )}
          {nextEvent?.submission_deadline && (
            <div className="bg-white dark:bg-neutral-900 rounded-2xl border border-slate-100 dark:border-neutral-800 p-6">
              <div className="flex items-center gap-2 mb-4">
                <div className="w-1.5 h-1.5 rounded-full bg-red-500 animate-pulse" />
                <p className="text-[10px] font-black uppercase tracking-widest text-slate-400">Submission Countdown — {nextEvent.year}</p>
              </div>
              <CountdownTimer deadline={nextEvent.submission_deadline} />
            </div>
          )}
          {nextEvent && (
            <div className="bg-white dark:bg-neutral-900 rounded-2xl border border-slate-100 dark:border-neutral-800 p-6">
              <p className="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-5">Event Timeline — {nextEvent.year}</p>
              <EventTimeline event={nextEvent} />
            </div>
          )}
          {!nextEvent && (!venue.events || venue.events.length === 0) && (
            <div className="text-center py-10 bg-slate-50 dark:bg-neutral-900 rounded-2xl border border-dashed border-slate-200 dark:border-neutral-800">
              <p className="text-slate-400 text-sm">No event data available for this venue.</p>
            </div>
          )}
        </div>
      )}

      {/* Papers tab */}
      {activeTab === 'papers' && (
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2 items-center">
            {availableYears.length > 0 && (
              <>
                <select value={yearFrom ?? ''} onChange={e => { setYearFrom(e.target.value ? Number(e.target.value) : null); setCurrentPage(1); }}
                  className="text-[11px] font-semibold px-2.5 py-1.5 rounded-lg bg-white dark:bg-neutral-900 border border-slate-200 dark:border-neutral-700 text-slate-600 dark:text-slate-300 focus:outline-none focus:border-violet-400">
                  <option value="">From year</option>
                  {availableYears.map(y => <option key={y} value={y}>{y}</option>)}
                </select>
                <span className="text-slate-400 text-xs">–</span>
                <select value={yearTo ?? ''} onChange={e => { setYearTo(e.target.value ? Number(e.target.value) : null); setCurrentPage(1); }}
                  className="text-[11px] font-semibold px-2.5 py-1.5 rounded-lg bg-white dark:bg-neutral-900 border border-slate-200 dark:border-neutral-700 text-slate-600 dark:text-slate-300 focus:outline-none focus:border-violet-400">
                  <option value="">To year</option>
                  {availableYears.map(y => <option key={y} value={y}>{y}</option>)}
                </select>
                {(yearFrom || yearTo) && <button onClick={() => { setYearFrom(null); setYearTo(null); }} className="text-[10px] font-semibold text-slate-400 hover:text-slate-600">Clear</button>}
              </>
            )}
            <select value={paperSort} onChange={e => { setPaperSort(e.target.value as PaperSort); setCurrentPage(1); }}
              className="text-[11px] font-semibold px-2.5 py-1.5 rounded-lg bg-white dark:bg-neutral-900 border border-slate-200 dark:border-neutral-700 text-slate-600 dark:text-slate-300 focus:outline-none focus:border-violet-400 ml-auto">
              <option value="pub_date_desc">Newest first</option>
              <option value="pub_date_asc">Oldest first</option>
              <option value="citations_desc">Most cited</option>
            </select>
          </div>

          {papersLoading ? (
            <div className="space-y-3">{[1,2,3].map(i => <div key={i} className="h-20 bg-slate-100 dark:bg-neutral-900 rounded-xl animate-pulse" />)}</div>
          ) : !papersPage || papersPage.items.length === 0 ? (
            <div className="text-center py-16 bg-slate-50 dark:bg-neutral-900 rounded-2xl border border-dashed border-slate-200 dark:border-neutral-800">
              <p className="text-4xl mb-3">📄</p>
              <p className="text-slate-400 text-sm font-semibold">No proceedings imported yet.</p>
            </div>
          ) : (
            <>
              <p className="text-[11px] text-slate-400 font-semibold">{papersPage.total} papers</p>
              <div className="space-y-2">{papersPage.items.map((p, i) => <PaperRow key={p.paper_id ?? i} paper={p} />)}</div>
              {papersPage.total > papersPage.page_size && (
                <div className="flex items-center justify-center gap-2 pt-2">
                  <button disabled={currentPage === 1} onClick={() => setCurrentPage(p => p - 1)} className="px-4 py-2 text-[11px] font-black uppercase tracking-widest rounded-xl border border-slate-200 dark:border-neutral-700 disabled:opacity-40 hover:border-violet-400 transition-colors">← Prev</button>
                  <span className="text-[11px] text-slate-400 font-semibold">Page {papersPage.page} of {Math.ceil(papersPage.total / papersPage.page_size)}</span>
                  <button disabled={!papersPage.has_more} onClick={() => setCurrentPage(p => p + 1)} className="px-4 py-2 text-[11px] font-black uppercase tracking-widest rounded-xl border border-slate-200 dark:border-neutral-700 disabled:opacity-40 hover:border-violet-400 transition-colors">Next →</button>
                </div>
              )}
            </>
          )}
        </div>
      )}

      {/* Related tab */}
      {activeTab === 'related' && (
        <div className="space-y-3">
          <div className="flex items-center gap-2 px-4 py-2.5 bg-amber-50 dark:bg-amber-900/20 border border-amber-100 dark:border-amber-800/40 rounded-xl">
            <p className="text-[11px] text-amber-700 dark:text-amber-400">
              Showing papers matched by topic to <strong>{venue.field}</strong> — not official proceedings.
            </p>
          </div>
          {relatedLoading ? (
            <div className="space-y-3">{[1,2,3].map(i => <div key={i} className="h-20 bg-slate-100 dark:bg-neutral-900 rounded-xl animate-pulse" />)}</div>
          ) : relatedPapers.length === 0 ? (
            <div className="text-center py-16 bg-slate-50 dark:bg-neutral-900 rounded-2xl border border-dashed border-slate-200 dark:border-neutral-800">
              <p className="text-slate-400 text-sm">No related papers found for this field.</p>
            </div>
          ) : (
            <div className="space-y-2">{relatedPapers.map((p, i) => <PaperRow key={p.paper_id ?? i} paper={p} />)}</div>
          )}
        </div>
      )}
    </div>
  );
};

export default VenueDashboard;
