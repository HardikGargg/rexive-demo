import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { fetchForYou, fetchClosingSoon } from '../../services/discoverService';
import type { DiscoverItem, UserProfile } from '../../types';
import { getMatchTier } from '../../types';
import { MatchGauge, MatchChip } from '../shared/MatchGauge';
import { RecommendedSection, DiscoverCard, DiscoverCardSkeleton } from '../shared/RecommendedSection';
import { CategoryBadge } from '../fellowships/FellowshipsBrowse';

interface ForYouHomeProps {
  dbUserId: number | null;
  hasProfile: boolean;
  profile?: UserProfile | null;
}

// ─── Profile context banner ───────────────────────────────────────────────────
const ProfileBanner: React.FC<{ profile?: UserProfile | null }> = ({ profile }) => {
  const navigate = useNavigate();
  if (!profile) return null;

  const chips = (profile.research_interests ?? '')
    .split(',')
    .map(s => s.trim())
    .filter(Boolean)
    .slice(0, 6);

  return (
    <div
      onClick={() => navigate('/settings')}
      className="flex items-center gap-4 px-4 py-3 bg-white dark:bg-neutral-900 border border-slate-100 dark:border-neutral-800 rounded-2xl cursor-pointer hover:border-violet-200 dark:hover:border-violet-800 transition-all group"
    >
      <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-violet-500 to-purple-600 flex items-center justify-center flex-shrink-0">
        <span className="text-white text-xs">🧬</span>
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-1">
          {profile.academic_background || 'Your research profile'}
        </p>
        <div className="flex flex-wrap gap-1.5">
          {chips.length > 0
            ? chips.map(chip => (
                <span key={chip} className="text-[9px] px-1.5 py-0.5 rounded bg-violet-50 dark:bg-violet-900/20 border border-violet-100 dark:border-violet-800 text-violet-600 dark:text-violet-400 font-semibold">
                  {chip}
                </span>
              ))
            : <span className="text-[11px] text-slate-400">Add research interests for better matches</span>
          }
        </div>
      </div>
      <span className="text-[10px] font-black text-slate-400 group-hover:text-violet-600 transition-colors uppercase tracking-widest flex-shrink-0">
        Edit →
      </span>
    </div>
  );
};

// ─── Hero Top Picks (2-col grid for ≥70% matches) ────────────────────────────
const TopPicksHero: React.FC<{ items: DiscoverItem[]; loading: boolean }> = ({ items, loading }) => {
  const navigate = useNavigate();
  if (!loading && items.length === 0) return null;

  const heroItems = items.slice(0, 4);

  const handleClick = (item: DiscoverItem) => {
    if (item.item_type.startsWith('venue_')) navigate(`/venues/${item.item_id}`);
    else navigate(`/fellowships/${item.item_id}`);
  };

  return (
    <div>
      <div className="flex items-center gap-2 mb-4">
        <span className="text-base">✨</span>
        <h3 className="text-[11px] font-black uppercase tracking-widest text-slate-400">Top Picks</h3>
        <span className="text-[9px] font-black px-1.5 py-0.5 rounded border border-violet-200 dark:border-violet-800 text-violet-500 bg-violet-50 dark:bg-violet-900/20 uppercase tracking-widest">≥70% match</span>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {[1, 2].map(i => (
            <div key={i} className="h-36 bg-slate-100 dark:bg-neutral-900 rounded-2xl animate-pulse" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {heroItems.map(item => {
            const isVenue = item.item_type.startsWith('venue_');
            const now = Date.now();
            const daysUntil = item.deadline
              ? Math.ceil((new Date(item.deadline).getTime() - now) / 86400000)
              : null;
            const reason = [item.meta?.field, item.meta?.category, item.meta?.domain]
              .filter(Boolean)
              .slice(0, 2)
              .join(' · ');

            return (
              <div
                key={`${item.item_type}:${item.item_id}`}
                id={`top-pick-${item.item_id}`}
                onClick={() => handleClick(item)}
                className="group relative bg-white dark:bg-neutral-900 border border-violet-100 dark:border-violet-900/40 rounded-2xl p-5 cursor-pointer hover:shadow-xl hover:shadow-violet-100 dark:hover:shadow-violet-900/20 hover:border-violet-300 dark:hover:border-violet-700 transition-all duration-200 flex flex-col gap-3 overflow-hidden"
              >
                {/* Subtle glow BG */}
                <div className="absolute inset-0 bg-gradient-to-br from-violet-50/60 to-transparent dark:from-violet-950/30 dark:to-transparent rounded-2xl pointer-events-none" />

                <div className="relative flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-1.5 flex-wrap mb-2">
                      {isVenue ? (
                        <span className={`text-[9px] px-1.5 py-0.5 rounded font-black uppercase tracking-widest border ${
                          item.item_type === 'venue_conference'
                            ? 'border-violet-300 text-violet-600 dark:text-violet-400 bg-violet-50 dark:bg-violet-900/30 dark:border-violet-700'
                            : 'border-sky-200 text-sky-600 dark:text-sky-400 bg-sky-50 dark:bg-sky-900/20 dark:border-sky-800'
                        }`}>
                          {item.item_type === 'venue_conference' ? 'Conference' : 'Journal'}
                        </span>
                      ) : (
                        <CategoryBadge category={(item.meta?.category as string) ?? item.subtitle} />
                      )}
                      <MatchChip similarity={item.similarity} />
                    </div>
                    <h3 className="text-base font-black text-black dark:text-white tracking-tight group-hover:text-violet-600 dark:group-hover:text-violet-400 transition-colors line-clamp-1">
                      {item.title}
                    </h3>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5 line-clamp-1">
                      {item.subtitle}
                    </p>
                  </div>
                </div>

                <MatchGauge similarity={item.similarity} className="relative" />

                {reason && (
                  <p className="relative text-[10px] text-slate-400 dark:text-slate-500 font-medium truncate">
                    {isVenue ? '🏛' : '🎓'} {reason}
                  </p>
                )}

                {daysUntil !== null && (
                  <div className={`relative flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-[10px] font-semibold w-fit ${
                    daysUntil < 0  ? 'bg-slate-50 dark:bg-neutral-800 text-slate-400' :
                    daysUntil < 14 ? 'bg-red-50 dark:bg-red-900/20 text-red-600 dark:text-red-400' :
                                     'bg-emerald-50 dark:bg-emerald-900/20 text-emerald-700 dark:text-emerald-400'
                  }`}>
                    <span>{daysUntil < 0 ? '⏳' : daysUntil < 14 ? '🔥' : '📅'}</span>
                    <span>
                      {daysUntil < 0 ? 'Deadline passed'
                        : daysUntil < 14 ? `${daysUntil}d left`
                        : `${daysUntil} days · ${new Date(item.deadline!).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}`}
                    </span>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

// ─── Main ─────────────────────────────────────────────────────────────────────
const ForYouHome: React.FC<ForYouHomeProps> = ({ dbUserId, hasProfile, profile }) => {
  const navigate = useNavigate();
  const [forYou,  setForYou]  = useState<DiscoverItem[]>([]);
  const [closing, setClosing] = useState<DiscoverItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!dbUserId || !hasProfile) { setLoading(false); return; }
    setLoading(true);
    Promise.all([fetchForYou(40, 0.15), fetchClosingSoon(30)])
      .then(([fy, cl]) => { setForYou(fy); setClosing(cl); })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [dbUserId, hasProfile]);

  // Partition by type
  const topPicks      = forYou.filter(i => getMatchTier(i.similarity) === 'excellent');
  const fellowships   = forYou.filter(i => i.item_type === 'fellowship');
  const conferences   = forYou.filter(i => i.item_type === 'venue_conference');
  const journals      = forYou.filter(i => i.item_type === 'venue_journal');
  const travelGrants  = fellowships.filter(i => (i.meta?.category as string) === 'Travel Grant');

  // ── No profile yet ──────────────────────────────────────────────
  if (!hasProfile) {
    return (
      <div className="space-y-8">
        <div className="relative overflow-hidden bg-gradient-to-br from-violet-600 via-purple-600 to-indigo-700 rounded-3xl p-8 text-white">
          <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,rgba(255,255,255,0.1),transparent)] pointer-events-none" />
          <div className="relative">
            <p className="text-violet-200 text-xs font-black uppercase tracking-widest mb-2">Welcome to Rexive</p>
            <h2 className="text-2xl font-black tracking-tight mb-3">
              Discover venues & fellowships<br />matched to your research.
            </h2>
            <p className="text-violet-100 text-sm mb-6 max-w-md leading-relaxed">
              Set up your research profile and we'll rank 1,700+ conferences, journals, and grants by relevance to your work — scored by semantic similarity.
            </p>
            <button
              id="complete-profile-btn"
              onClick={() => navigate('/settings')}
              className="px-6 py-3 bg-white text-violet-700 font-black text-xs uppercase tracking-widest rounded-xl hover:bg-violet-50 transition-all shadow-lg"
            >
              Complete Profile →
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {[
            { icon: '🎓', title: 'Fellowships & Grants', desc: 'Browse curated funding opportunities worldwide', to: '/fellowships' },
            { icon: '🏛', title: 'Venues',               desc: 'Track conference & journal deadlines',             to: '/venues' },
            { icon: '🔔', title: 'Follow & Get Alerts',  desc: 'Never miss a deadline with smart reminders',      to: '/fellowships' },
          ].map(card => (
            <div
              key={card.title}
              onClick={() => navigate(card.to)}
              className="bg-white dark:bg-neutral-900 border border-slate-100 dark:border-neutral-800 rounded-2xl p-5 cursor-pointer hover:shadow-md hover:border-violet-200 dark:hover:border-violet-800 transition-all group"
            >
              <p className="text-2xl mb-3">{card.icon}</p>
              <h3 className="text-sm font-black text-black dark:text-white mb-1 group-hover:text-violet-600 dark:group-hover:text-violet-400 transition-colors">{card.title}</h3>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">{card.desc}</p>
            </div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-10">
      {/* Page header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-2xl font-black text-black dark:text-white tracking-tight">For You</h2>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            {loading ? 'Finding matches for your research…'
              : forYou.length > 0 ? `${forYou.length} matches personalised to your profile`
              : 'No strong matches yet — try refining your profile.'}
          </p>
        </div>
      </div>

      {/* Profile context banner */}
      <ProfileBanner profile={profile} />

      {/* Top Picks hero grid — only excellent matches */}
      {(loading || topPicks.length > 0) && (
        <TopPicksHero items={topPicks} loading={loading} />
      )}

      {/* Closing soon */}
      {(loading || closing.length > 0) && (
        <RecommendedSection title="Closing Soon" emoji="🔥" items={closing} loading={loading} />
      )}

      {/* Conferences */}
      <RecommendedSection title="Conferences" emoji="🏛" items={conferences} loading={loading} />

      {/* Journals */}
      <RecommendedSection title="Journals" emoji="📖" items={journals} loading={loading} />

      {/* Fellowships & Grants */}
      <RecommendedSection
        title="Fellowships & Grants"
        emoji="🎓"
        items={fellowships.filter(i => (i.meta?.category as string) !== 'Travel Grant')}
        loading={loading}
      />

      {/* Travel Grants */}
      {travelGrants.length > 0 && (
        <RecommendedSection title="Travel Grants" emoji="✈️" items={travelGrants} loading={loading} />
      )}

      {/* No-results empty state */}
      {!loading && forYou.length === 0 && (
        <div className="text-center py-16 bg-slate-50 dark:bg-neutral-900 rounded-3xl border border-dashed border-slate-200 dark:border-neutral-800">
          <p className="text-4xl mb-3">🔭</p>
          <p className="text-slate-700 dark:text-slate-300 font-black text-sm">No strong matches yet</p>
          <p className="text-sm text-slate-400 mt-2 max-w-xs mx-auto leading-relaxed">
            Add more detail to your research statement and interests for better recommendations.
          </p>
          <button
            id="refine-profile-btn"
            onClick={() => navigate('/settings')}
            className="mt-5 px-5 py-2.5 bg-black dark:bg-white text-white dark:text-black font-black text-xs uppercase tracking-widest rounded-xl hover:bg-zinc-800 dark:hover:bg-slate-200 transition-all"
          >
            Refine Profile →
          </button>
        </div>
      )}
    </div>
  );
};

export default ForYouHome;
