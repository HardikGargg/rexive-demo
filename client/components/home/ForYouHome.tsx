import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { fetchForYou, fetchClosingSoon } from '../../services/discoverService';
import type { DiscoverItem } from '../../types';
import { CategoryBadge } from '../fellowships/FellowshipsBrowse';

interface ForYouHomeProps {
  dbUserId: number | null;
  hasProfile: boolean;
}

// ─── Discover card ────────────────────────────────────────────────────────────
const DiscoverCard: React.FC<{ item: DiscoverItem }> = ({ item }) => {
  const navigate = useNavigate();
  const isVenue = item.item_type.startsWith('venue_');
  const now = Date.now();
  const daysUntil = item.deadline
    ? Math.ceil((new Date(item.deadline).getTime() - now) / 86400000)
    : null;

  const handleClick = () => {
    if (isVenue) navigate(`/venues/${item.item_id}`);
    else navigate(`/fellowships/${item.item_id}`);
  };

  return (
    <div
      onClick={handleClick}
      className="group bg-white dark:bg-neutral-900 border border-slate-100 dark:border-neutral-800 rounded-2xl p-5 cursor-pointer hover:shadow-md hover:border-slate-200 dark:hover:border-neutral-700 transition-all duration-200 flex flex-col gap-3 min-w-[260px] max-w-[320px]"
    >
      <div className="flex items-start gap-2">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-1.5 mb-1.5 flex-wrap">
            {isVenue ? (
              <span className={`text-[9px] px-1.5 py-0.5 rounded font-black uppercase tracking-widest border ${
                item.item_type === 'venue_conference'
                  ? 'border-violet-200 text-violet-600 dark:text-violet-400 bg-violet-50 dark:bg-violet-900/20 dark:border-violet-800'
                  : 'border-sky-200 text-sky-600 dark:text-sky-400 bg-sky-50 dark:bg-sky-900/20 dark:border-sky-800'
              }`}>
                {item.item_type === 'venue_conference' ? 'Conference' : 'Journal'}
              </span>
            ) : (
              <CategoryBadge category={(item.meta?.category as string) ?? item.subtitle} />
            )}
            <span className="text-[9px] font-black text-violet-500 dark:text-violet-400 bg-violet-50 dark:bg-violet-900/20 px-1.5 py-0.5 rounded border border-violet-100 dark:border-violet-800">
              {Math.round(item.similarity * 100)}% match
            </span>
          </div>
          <h3 className="text-sm font-black text-black dark:text-white tracking-tight leading-tight group-hover:text-violet-600 dark:group-hover:text-violet-400 transition-colors line-clamp-2">
            {item.title}
          </h3>
          <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5 line-clamp-1">{item.subtitle}</p>
        </div>
      </div>

      {daysUntil !== null && (
        <div className={`flex items-center gap-2 px-3 py-1.5 rounded-xl text-[10px] font-semibold ${
          daysUntil < 0 ? 'bg-slate-50 dark:bg-neutral-800 text-slate-400' :
          daysUntil < 14 ? 'bg-red-50 dark:bg-red-900/20 text-red-600 dark:text-red-400' :
          'bg-emerald-50 dark:bg-emerald-900/20 text-emerald-700 dark:text-emerald-400'
        }`}>
          {daysUntil < 0 ? `⏳ Closed` : daysUntil < 14 ? `🔥 ${daysUntil}d left` : `📅 ${daysUntil} days`}
        </div>
      )}
    </div>
  );
};

// ─── Section ─────────────────────────────────────────────────────────────────
const Section: React.FC<{
  title: string;
  emoji: string;
  items: DiscoverItem[];
  loading: boolean;
}> = ({ title, emoji, items, loading }) => {
  if (!loading && items.length === 0) return null;

  return (
    <div>
      <div className="flex items-center gap-2 mb-4">
        <span className="text-lg">{emoji}</span>
        <h3 className="text-[11px] font-black uppercase tracking-widest text-slate-400">{title}</h3>
      </div>
      {loading ? (
        <div className="flex gap-4 overflow-x-auto pb-2">
          {[1,2,3].map(i => <div key={i} className="h-32 w-72 bg-slate-100 dark:bg-neutral-900 rounded-2xl animate-pulse flex-shrink-0" />)}
        </div>
      ) : (
        <div className="flex gap-4 overflow-x-auto pb-2">
          {items.map(item => <DiscoverCard key={`${item.item_type}:${item.item_id}`} item={item} />)}
        </div>
      )}
    </div>
  );
};

// ─── Main ─────────────────────────────────────────────────────────────────────
const ForYouHome: React.FC<ForYouHomeProps> = ({ dbUserId, hasProfile }) => {
  const navigate = useNavigate();
  const [forYou,   setForYou]   = useState<DiscoverItem[]>([]);
  const [closing,  setClosing]  = useState<DiscoverItem[]>([]);
  const [loading,  setLoading]  = useState(true);

  useEffect(() => {
    if (!dbUserId || !hasProfile) { setLoading(false); return; }
    setLoading(true);
    Promise.all([fetchForYou(20), fetchClosingSoon(30)])
      .then(([fy, cl]) => { setForYou(fy); setClosing(cl); })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [dbUserId, hasProfile]);

  const fellowships   = forYou.filter(i => i.item_type === 'fellowship');
  const conferences   = forYou.filter(i => i.item_type === 'venue_conference');
  const journals      = forYou.filter(i => i.item_type === 'venue_journal');
  const travelGrants  = forYou.filter(i => (i.meta?.category as string) === 'Travel Grant');

  if (!hasProfile) {
    return (
      <div className="space-y-8">
        <div className="bg-gradient-to-br from-violet-50 to-indigo-50 dark:from-violet-950/20 dark:to-indigo-950/20 rounded-2xl border border-violet-100 dark:border-violet-900/40 p-8">
          <h2 className="text-2xl font-black text-black dark:text-white tracking-tight mb-2">Welcome to Rexive</h2>
          <p className="text-slate-600 dark:text-slate-400 mb-6 max-w-md">
            Complete your research profile to see personalised fellowships, venues, and grants — ranked by relevance to your work.
          </p>
          <button
            onClick={() => navigate('/settings')}
            className="px-6 py-3 bg-black dark:bg-white text-white dark:text-black font-black text-xs uppercase tracking-widest rounded-xl hover:bg-zinc-800 dark:hover:bg-slate-200 transition-all shadow-md"
          >
            Complete Profile →
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {[
            { icon: '🎓', title: 'Fellowships & Grants', desc: 'Browse curated funding opportunities', to: '/fellowships' },
            { icon: '🏛', title: 'Venues',               desc: 'Track conference & journal deadlines', to: '/venues' },
            { icon: '🔔', title: 'Follow & Get Alerts',  desc: 'Never miss a deadline', to: '/fellowships' },
          ].map(card => (
            <div key={card.title} onClick={() => navigate(card.to)}
              className="bg-white dark:bg-neutral-900 border border-slate-100 dark:border-neutral-800 rounded-2xl p-5 cursor-pointer hover:shadow-md transition-all">
              <p className="text-2xl mb-2">{card.icon}</p>
              <h3 className="text-sm font-black text-black dark:text-white mb-1">{card.title}</h3>
              <p className="text-[11px] text-slate-500">{card.desc}</p>
            </div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-10">
      <div>
        <h2 className="text-2xl font-black text-black dark:text-white tracking-tight">For You</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">Personalised for your research profile.</p>
      </div>

      {/* Closing soon */}
      {(loading || closing.length > 0) && (
        <Section title="Closing Soon" emoji="🔥" items={closing} loading={loading} />
      )}

      {/* Mixed recommended */}
      <Section title="Recommended for You" emoji="✨" items={loading ? [] : [...fellowships.slice(0,6), ...conferences.slice(0,3), ...journals.slice(0,3)]} loading={loading} />

      <Section title="Conferences" emoji="🏛" items={conferences} loading={loading} />
      <Section title="Journals" emoji="📖" items={journals} loading={loading} />

      {travelGrants.length > 0 && (
        <Section title="Travel Grants" emoji="✈️" items={travelGrants} loading={loading} />
      )}

      {!loading && forYou.length === 0 && (
        <div className="text-center py-16 bg-slate-50 dark:bg-neutral-900 rounded-2xl border border-dashed border-slate-200 dark:border-neutral-800">
          <p className="text-4xl mb-3">🔭</p>
          <p className="text-slate-500 font-semibold">No matches yet</p>
          <p className="text-sm text-slate-400 mt-1 max-w-xs mx-auto">Update your research statement in Settings to improve recommendations.</p>
          <button onClick={() => navigate('/settings')} className="mt-4 px-5 py-2.5 bg-black dark:bg-white text-white dark:text-black font-black text-xs uppercase tracking-widest rounded-xl">
            Edit Profile
          </button>
        </div>
      )}
    </div>
  );
};

export default ForYouHome;
