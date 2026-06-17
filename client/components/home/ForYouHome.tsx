import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { fetchForYou, fetchClosingSoon } from '../../services/discoverService';
import type { DiscoverItem, UserProfile } from '../../types';
import { getMatchTier } from '../../types';
import { MatchGauge, MatchChip } from '../shared/MatchGauge';
import { RecommendedSection, DiscoverCard, DiscoverCardSkeleton } from '../shared/RecommendedSection';
import { CategoryBadge } from '../fellowships/FellowshipsBrowse';
import {
  Sparkles,
  MapPin,
  Calendar,
  Bookmark,
  Award,
  Clock,
  ArrowRight,
  Brain,
  Dna,
  Leaf,
  GraduationCap,
} from 'lucide-react';

interface ForYouHomeProps {
  dbUserId: number | null;
  hasProfile: boolean;
  profile?: UserProfile | null;
}

// ─── Profile banner ───────────────────────────────────────────────────────────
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
      className="flex items-center gap-4 px-5 py-4 bg-white border border-[#c6c6cd] rounded-xl cursor-pointer hover:border-[#006a61]/60 transition-all group shadow-sm"
    >
      <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-[#006a61] to-teal-400 flex items-center justify-center flex-shrink-0">
        <span className="text-white text-xs">🧬</span>
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-1">
          {profile.academic_background || 'Your research profile'}
        </p>
        <div className="flex flex-wrap gap-1.5">
          {chips.length > 0
            ? chips.map(chip => (
                <span key={chip} className="text-[9px] px-1.5 py-0.5 rounded bg-[#e5eeff] border border-[#d3e4fe] text-[#0b1c30] font-semibold">
                  {chip}
                </span>
              ))
            : <span className="text-[11px] text-slate-400">Add research interests for better matches</span>
          }
        </div>
      </div>
      <span className="text-[10px] font-bold text-slate-400 group-hover:text-[#006a61] transition-colors uppercase tracking-widest flex-shrink-0">
        Edit →
      </span>
    </div>
  );
};

// ─── Top Picks Hero (≥70% match) ─────────────────────────────────────────────
const TopPicksHero: React.FC<{ items: DiscoverItem[]; loading: boolean }> = ({ items, loading }) => {
  const navigate = useNavigate();
  if (!loading && items.length === 0) return null;

  const heroItems = items.slice(0, 4);

  const handleClick = (item: DiscoverItem) => {
    if (item.item_type.startsWith('venue_')) navigate(`/venues/${item.item_id}`);
    else navigate(`/fellowships/${item.item_id}`);
  };

  return (
    <section className="space-y-4">
      <div className="flex items-center gap-2">
        <Sparkles className="w-5 h-5 text-[#006a61] fill-[#d3e4fe]" />
        <h3 className="text-xl font-serif font-semibold text-[#0b1c30] flex items-center gap-2">
          Top Picks
          <span className="text-[9px] font-bold px-1.5 py-0.5 rounded border border-[#d3e4fe] text-[#006a61] bg-[#e5eeff] uppercase tracking-widest ml-1">≥70% match</span>
        </h3>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {[1, 2].map(i => (
            <div key={i} className="h-36 bg-slate-100 rounded-xl animate-pulse" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {heroItems.map(item => {
            const isVenue   = item.item_type.startsWith('venue_');
            const now       = Date.now();
            const daysUntil = item.deadline
              ? Math.ceil((new Date(item.deadline).getTime() - now) / 86400000)
              : null;
            const reason = [item.meta?.field, item.meta?.category, item.meta?.domain]
              .filter(Boolean).slice(0, 2).join(' · ');

            return (
              <article
                key={`${item.item_type}:${item.item_id}`}
                id={`top-pick-${item.item_id}`}
                onClick={() => handleClick(item)}
                className="group relative bg-white border border-[#d3e4fe] rounded-xl p-5 cursor-pointer hover:shadow-lg hover:border-[#006a61]/60 transition-all duration-200 flex flex-col gap-3 overflow-hidden"
              >
                {/* Subtle gradient */}
                <div className="absolute inset-0 bg-gradient-to-br from-[#e5eeff]/40 to-transparent rounded-xl pointer-events-none" />

                <div className="relative flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-1.5 flex-wrap mb-2">
                      {isVenue ? (
                        <span className={`text-[9px] px-1.5 py-0.5 rounded font-bold uppercase tracking-widest border ${
                          item.item_type === 'venue_conference'
                            ? 'border-[#d3e4fe] text-[#006a61] bg-[#e5eeff]'
                            : 'border-sky-200 text-sky-600 bg-sky-50'
                        }`}>
                          {item.item_type === 'venue_conference' ? 'Conference' : 'Journal'}
                        </span>
                      ) : (
                        <CategoryBadge category={(item.meta?.category as string) ?? item.subtitle} />
                      )}
                      <MatchChip similarity={item.similarity} />
                    </div>
                    <h3 className="text-base font-serif font-bold text-[#0b1c30] group-hover:text-[#006a61] transition-colors line-clamp-1">
                      {item.title}
                    </h3>
                    <p className="text-[11px] text-slate-500 mt-0.5 line-clamp-1">{item.subtitle}</p>
                  </div>
                </div>

                <MatchGauge similarity={item.similarity} className="relative" />

                {reason && (
                  <p className="relative text-[10px] text-slate-400 font-medium truncate">
                    {isVenue ? '🏛' : '🎓'} {reason}
                  </p>
                )}

                {daysUntil !== null && (
                  <div className={`relative flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-[10px] font-semibold w-fit ${
                    daysUntil < 0  ? 'bg-slate-50 text-slate-400' :
                    daysUntil < 14 ? 'bg-rose-50 text-rose-600 border border-rose-100' :
                                     'bg-[#e5eeff] text-[#006a61] border border-[#d3e4fe]'
                  }`}>
                    <span>{daysUntil < 0 ? '⏳' : daysUntil < 14 ? '🔥' : '📅'}</span>
                    <span>
                      {daysUntil < 0 ? 'Deadline passed'
                        : daysUntil < 14 ? `${daysUntil}d left`
                        : `${daysUntil} days · ${new Date(item.deadline!).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}`}
                    </span>
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}
    </section>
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
  const topPicks     = forYou.filter(i => getMatchTier(i.similarity) === 'excellent');
  const fellowships  = forYou.filter(i => i.item_type === 'fellowship');
  const conferences  = forYou.filter(i => i.item_type === 'venue_conference');
  const journals     = forYou.filter(i => i.item_type === 'venue_journal');
  const travelGrants = fellowships.filter(i => (i.meta?.category as string) === 'Travel Grant');

  // ── No profile yet ──
  if (!hasProfile) {
    return (
      <div className="space-y-8">
        {/* Hero onboarding CTA */}
        <div className="relative overflow-hidden bg-[#131b2e] rounded-2xl p-8 text-white">
          <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,rgba(211,228,254,0.08),transparent)] pointer-events-none" />
          <div className="relative">
            <p className="text-[#86f2e4] text-xs font-bold uppercase tracking-widest mb-2">Welcome to Rexive</p>
            <h2 className="text-2xl font-serif font-bold tracking-tight mb-3">
              Discover venues &amp; fellowships<br />matched to your research.
            </h2>
            <p className="text-slate-400 text-sm mb-6 max-w-md leading-relaxed">
              Set up your research profile and we'll rank 1,700+ conferences, journals, and grants by relevance to your work — scored by semantic similarity.
            </p>
            <button
              id="complete-profile-btn"
              onClick={() => navigate('/settings')}
              className="inline-flex items-center gap-2 px-6 py-3 bg-white text-[#0b1c30] font-bold text-xs uppercase tracking-widest rounded-xl hover:bg-slate-100 transition-all shadow-lg"
            >
              Complete Profile
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {[
            { icon: '🎓', title: 'Fellowships & Grants', desc: 'Browse curated funding opportunities worldwide',  to: '/fellowships' },
            { icon: '🏛', title: 'Venues',               desc: 'Track conference & journal deadlines',             to: '/venues'      },
            { icon: '🔔', title: 'Follow & Get Alerts',  desc: 'Never miss a deadline with smart reminders',      to: '/fellowships' },
          ].map(card => (
            <div
              key={card.title}
              onClick={() => navigate(card.to)}
              className="bg-white border border-[#c6c6cd] rounded-xl p-5 cursor-pointer hover:shadow-md hover:border-[#006a61]/50 transition-all group"
            >
              <p className="text-2xl mb-3">{card.icon}</p>
              <h3 className="text-sm font-serif font-bold text-[#0b1c30] mb-1 group-hover:text-[#006a61] transition-colors">{card.title}</h3>
              <p className="text-[11px] text-slate-500">{card.desc}</p>
            </div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-10">
      {/* Page header */}
      <header className="flex items-end justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <h2 className="text-3xl font-serif font-semibold text-[#0b1c30] tracking-tight">Dashboard</h2>
          <p className="text-sm text-slate-500 mt-2">
            {loading ? 'Finding matches for your research…'
              : forYou.length > 0 ? `${forYou.length} matches personalised to your profile`
              : 'No strong matches yet — try refining your profile.'}
          </p>
        </div>
      </header>

      {/* Profile context banner */}
      <ProfileBanner profile={profile} />

      {/* Top Picks hero */}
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

      {/* Empty state */}
      {!loading && forYou.length === 0 && (
        <div className="text-center py-16 bg-white border border-dashed border-[#c6c6cd] rounded-2xl">
          <p className="text-4xl mb-3">🔭</p>
          <p className="text-[#0b1c30] font-serif font-bold text-base">No strong matches yet</p>
          <p className="text-sm text-slate-400 mt-2 max-w-xs mx-auto leading-relaxed">
            Add more detail to your research statement and interests for better recommendations.
          </p>
          <button
            id="refine-profile-btn"
            onClick={() => navigate('/settings')}
            className="mt-5 px-5 py-2.5 bg-[#131b2e] text-white font-bold text-xs uppercase tracking-widest rounded-xl hover:bg-slate-700 transition-all"
          >
            Refine Profile →
          </button>
        </div>
      )}
    </div>
  );
};

export default ForYouHome;
