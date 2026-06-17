import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { fetchFollowedVenues, toggleFollowVenue } from '../../services/venueService';
import type { Venue } from '../../types';

interface ArchiveSectionProps {
  dbUserId: number | null;
  onVenueClick: (venueId: string) => void;
}

const CountdownBadge: React.FC<{ deadline: string | null }> = ({ deadline }) => {
  const [display, setDisplay] = useState('');

  useEffect(() => {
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
  }, [deadline]);

  if (!deadline || !display) return null;
  const urgent = display !== 'Closed' && parseInt(display) < 14;

  return (
    <span className={`text-[9px] font-black px-1.5 py-0.5 rounded tabular-nums ${
      display === 'Closed'
        ? 'bg-slate-100 dark:bg-neutral-800 text-slate-400'
        : urgent
          ? 'bg-red-500 text-white animate-pulse'
          : 'bg-emerald-100 dark:bg-emerald-900/40 text-emerald-700 dark:text-emerald-400'
    }`}>
      {display === 'Closed' ? '—' : `⏱ ${display}`}
    </span>
  );
};

const VenueRow: React.FC<{
  venue: Venue;
  onVenueClick: (id: string) => void;
  onUnfollow: (id: string) => void;
}> = ({ venue, onVenueClick, onUnfollow }) => {
  const [hovered, setHovered] = useState(false);

  return (
    <div
      className="group/row flex items-center justify-between gap-2 px-2 py-1.5 rounded-lg cursor-pointer hover:bg-white/5 transition-colors"
      onClick={() => onVenueClick(venue.id)}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <div className="flex items-center gap-2 min-w-0">
        <span className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${venue.type === 'conference' ? 'bg-violet-500' : 'bg-sky-500'}`} />
        <div className="flex items-center gap-1.5 min-w-0">
          <span className="text-[12px] font-bold text-slate-200 truncate">{venue.acronym}</span>
          {venue.has_new_papers && (
            <span className="text-[8px] font-black bg-violet-600 text-white px-1 py-0.5 rounded uppercase tracking-widest flex-shrink-0">NEW</span>
          )}
          {venue.has_deadline_update && (
            <span className="text-[8px] font-black bg-amber-500 text-white px-1 py-0.5 rounded uppercase tracking-widest flex-shrink-0">UPD</span>
          )}
          {venue.core_rank && venue.core_rank !== 'N/A' && (
            <span className={`text-[8px] font-bold px-1 py-0.5 rounded border flex-shrink-0 ${
              venue.core_rank === 'A*' ? 'border-amber-400 text-amber-600 dark:text-amber-400 bg-amber-50 dark:bg-amber-900/20'
              : venue.core_rank === 'A' ? 'border-blue-400 text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-900/20'
              : 'border-slate-300 text-slate-500 bg-slate-50 dark:bg-neutral-800'
            }`}>
              {venue.core_rank}
            </span>
          )}
        </div>
      </div>
      <div className="flex items-center gap-1 flex-shrink-0">
        {hovered ? (
          <button
            onClick={e => { e.stopPropagation(); onUnfollow(venue.id); }}
            className="text-[9px] font-black text-red-400 hover:text-red-600 px-1.5 py-0.5 rounded hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors uppercase"
          >
            Unfollow
          </button>
        ) : (
          <CountdownBadge deadline={venue.next_event?.submission_deadline ?? null} />
        )}
      </div>
    </div>
  );
};

const ArchiveSection: React.FC<ArchiveSectionProps> = ({ dbUserId, onVenueClick }) => {
  const [isOpen, setIsOpen] = useState(true);
  const [venues, setVenues] = useState<Venue[]>([]);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    if (!dbUserId) return;
    setLoading(true);
    try {
      const data = await fetchFollowedVenues(dbUserId);
      setVenues(data);
    } catch (e) {
      console.error('Archive load error:', e);
    } finally {
      setLoading(false);
    }
  }, [dbUserId]);

  useEffect(() => { load(); }, [load]);

  const handleUnfollow = async (venueId: string) => {
    if (!dbUserId) return;
    try {
      await toggleFollowVenue(venueId, dbUserId);
      setVenues(prev => prev.filter(v => v.id !== venueId));
    } catch (e) {
      console.error('Unfollow failed:', e);
    }
  };

  const displayVenues = venues.slice(0, 3);
  const conferences = displayVenues.filter(v => v.type === 'conference');
  const journals    = displayVenues.filter(v => v.type === 'journal');

  if (!dbUserId) return null;

  return (
    <div className="mt-2">
      <button
        onClick={() => setIsOpen(p => !p)}
        className="flex items-center justify-between w-full px-4 py-1.5 group"
      >
        <span className="text-[10px] font-bold text-slate-300 dark:text-slate-700 uppercase tracking-[0.2em]">
          Followed Venues
        </span>
        <div className="flex items-center gap-1">
          {venues.length > 0 && (
            <span className="text-[9px] font-black bg-slate-100 dark:bg-neutral-800 text-slate-500 dark:text-slate-400 px-1.5 py-0.5 rounded-full">
              {venues.length}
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
            <div className="w-4 h-4 border-2 border-slate-200 dark:border-neutral-700 border-t-violet-500 rounded-full animate-spin" />
          </div>
        ) : venues.length === 0 ? (
          <p className="px-4 text-[11px] text-slate-400 dark:text-slate-600 py-2 italic">No venues followed yet.</p>
        ) : (
          <div className="px-2 space-y-3 pb-2">
            {conferences.length > 0 && (
              <div>
                <p className="px-2 text-[9px] font-black text-violet-500/70 uppercase tracking-[0.18em] mb-1">Conferences</p>
                <div className="space-y-0.5">
                  {conferences.map(v => (
                    <VenueRow key={v.id} venue={v} onVenueClick={onVenueClick} onUnfollow={handleUnfollow} />
                  ))}
                </div>
              </div>
            )}
            {journals.length > 0 && (
              <div>
                <p className="px-2 text-[9px] font-black text-sky-500/70 uppercase tracking-[0.18em] mb-1">Journals</p>
                <div className="space-y-0.5">
                  {journals.map(v => (
                    <VenueRow key={v.id} venue={v} onVenueClick={onVenueClick} onUnfollow={handleUnfollow} />
                  ))}
                </div>
              </div>
            )}
            {venues.length > 3 && (
              <div className="px-2 pt-2">
                <Link to="/followed-venues" className="block text-center text-[10px] font-bold text-violet-500 hover:text-violet-700 bg-violet-50 dark:bg-violet-900/20 py-1.5 rounded-lg uppercase tracking-widest transition-colors">
                  View All ({venues.length})
                </Link>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default ArchiveSection;
