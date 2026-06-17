import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { fetchFollowedVenues, toggleFollowVenue } from '../../services/venueService';
import type { Venue } from '../../types';

const FollowedVenuesPage: React.FC<{ dbUserId: number | null }> = ({ dbUserId }) => {
  const navigate = useNavigate();
  const [venues, setVenues] = useState<Venue[]>([]);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    if (!dbUserId) return;
    setLoading(true);
    try {
      const data = await fetchFollowedVenues(dbUserId);
      setVenues(data);
    } catch (e) {
      console.error('Followed load error:', e);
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

  const conferences = venues.filter(v => v.type === 'conference');
  const journals    = venues.filter(v => v.type === 'journal');

  if (!dbUserId) return null;

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-serif font-bold text-[#0b1c30]">Followed Venues</h1>
        <button onClick={() => navigate(-1)} className="text-sm font-semibold text-slate-500 hover:text-slate-800">
          ← Back
        </button>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {[1,2,3,4,5,6].map(i => <div key={i} className="h-32 bg-slate-100 rounded-xl animate-pulse" />)}
        </div>
      ) : venues.length === 0 ? (
        <div className="text-center py-16 bg-white border border-dashed border-slate-300 rounded-2xl">
          <p className="text-slate-500 font-semibold mb-2">You aren't following any venues yet.</p>
          <button onClick={() => navigate('/venues')} className="text-[#006a61] font-bold hover:underline">
            Browse Venues
          </button>
        </div>
      ) : (
        <div className="space-y-8">
          {conferences.length > 0 && (
            <div className="space-y-4">
              <h2 className="text-sm font-bold text-slate-500 uppercase tracking-widest border-b border-slate-200 pb-2">Conferences ({conferences.length})</h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {conferences.map(v => (
                  <VenueCard key={v.id} venue={v} onUnfollow={() => handleUnfollow(v.id)} onClick={() => navigate(`/venues/${v.id}`)} />
                ))}
              </div>
            </div>
          )}
          {journals.length > 0 && (
            <div className="space-y-4">
              <h2 className="text-sm font-bold text-slate-500 uppercase tracking-widest border-b border-slate-200 pb-2">Journals ({journals.length})</h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {journals.map(v => (
                  <VenueCard key={v.id} venue={v} onUnfollow={() => handleUnfollow(v.id)} onClick={() => navigate(`/venues/${v.id}`)} />
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

const VenueCard: React.FC<{ venue: Venue; onUnfollow: () => void; onClick: () => void }> = ({ venue, onUnfollow, onClick }) => {
  return (
    <div onClick={onClick} className="bg-white border border-[#c6c6cd] rounded-xl p-4 cursor-pointer hover:border-[#006a61] hover:shadow-md transition-all flex flex-col gap-3 relative group">
      <div className="flex items-start justify-between">
        <h3 className="font-serif font-bold text-[#0b1c30] group-hover:text-[#006a61] transition-colors line-clamp-1 pr-2">{venue.acronym}</h3>
        {venue.core_rank && venue.core_rank !== 'N/A' && (
          <span className={`flex-shrink-0 text-[10px] font-bold px-1.5 py-0.5 rounded border uppercase tracking-widest ${
            venue.core_rank === 'A*' ? 'border-amber-200 text-amber-600 bg-amber-50'
            : venue.core_rank === 'A' ? 'border-blue-200 text-blue-600 bg-blue-50'
            : 'border-slate-200 text-slate-500 bg-slate-50'
          }`}>
            {venue.core_rank}
          </span>
        )}
      </div>
      <p className="text-[11px] text-slate-500 line-clamp-2 min-h-[32px]">{venue.full_name}</p>
      <div className="flex items-center justify-between mt-auto pt-2 border-t border-slate-100">
        <span className="text-[10px] font-semibold text-slate-400">
          {venue.next_event?.submission_deadline ? new Date(venue.next_event.submission_deadline).toLocaleDateString() : 'No upcoming deadline'}
        </span>
        <button onClick={e => { e.stopPropagation(); onUnfollow(); }} className="text-[10px] font-bold text-slate-400 hover:text-red-500 uppercase tracking-widest transition-colors">
          Unfollow
        </button>
      </div>
    </div>
  );
};

export default FollowedVenuesPage;
