import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { fetchForYou, fetchClosingSoon, fetchRecommendedVenues, fetchRecommendedFellowships } from '../../services/discoverService';
import type { DiscoverItem, UserProfile } from '../../types';
import { getMatchTier } from '../../types';
import {
  Search, Bookmark, MapPin, Calendar, Sparkles, ChevronLeft, ChevronRight,
  DollarSign, MoreHorizontal, Award, GraduationCap, Leaf, Brain, Dna, ArrowRight
} from 'lucide-react';

interface ForYouHomeProps {
  dbUserId: number | null;
  hasProfile: boolean;
  profile?: UserProfile | null;
}

// ─── Main ─────────────────────────────────────────────────────────────────────
const ForYouHome: React.FC<ForYouHomeProps> = ({ dbUserId, hasProfile, profile }) => {
  const navigate = useNavigate();
  const [forYou,  setForYou]  = useState<DiscoverItem[]>([]);
  const [closing, setClosing] = useState<DiscoverItem[]>([]);
  const [loading, setLoading] = useState(true);

  const [searchQuery, setSearchQuery] = useState('');
  const [fellowshipIndex, setFellowshipIndex] = useState(0);

  useEffect(() => {
    if (!dbUserId) { setLoading(false); return; }
    setLoading(true);
    // Lower similarity floor to 0.0 — the backend now returns top A* venues
    // as fallback when there's no vector, so we always get results.
    const forYouP = hasProfile
      ? fetchForYou(40, 0.0)
      : fetchRecommendedVenues(16, 0.0).then(async (venues) => {
          const fellows = await fetchRecommendedFellowships(10, 0.0);
          return [...venues, ...fellows];
        });

    Promise.all([forYouP, fetchClosingSoon(30)])
      .then(([fy, cl]) => { setForYou(fy); setClosing(cl); })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [dbUserId, hasProfile]);

  // Partition data
  const topVenues = forYou.filter(i => i.item_type.startsWith('venue_'));
  const heroVenue = topVenues.length > 0 ? topVenues[0] : null;
  const standardRecommendations = topVenues.slice(1, 3);
  
  const fellowships = forYou.filter(i => i.item_type === 'fellowship');
  const totalFellowships = fellowships.length;
  const visibleFellowships = fellowships.slice(fellowshipIndex, fellowshipIndex + 3);

  const prevFellowship = () => {
    if (fellowshipIndex > 0) setFellowshipIndex(prev => prev - 1);
    else setFellowshipIndex(Math.max(0, totalFellowships - 3));
  };
  const nextFellowship = () => {
    if (fellowshipIndex < totalFellowships - 3) setFellowshipIndex(prev => prev + 1);
    else setFellowshipIndex(0);
  };

  const getFellowshipIcon = (name: string) => {
    if (!name) return <GraduationCap className="w-5 h-5 text-teal-600" />;
    if (name.includes('Kavli') || name.includes('Neuroscience')) return <Brain className="w-5 h-5 text-teal-600" />;
    if (name.includes('Turing') || name.includes('Quantum')) return <Dna className="w-5 h-5 text-teal-600" />;
    if (name.includes('Climate') || name.includes('Sustainable')) return <Leaf className="w-5 h-5 text-teal-600" />;
    return <GraduationCap className="w-5 h-5 text-teal-600" />;
  };

  // ── No profile yet ──
  if (!loading && !hasProfile) {
    return (
      <div className="space-y-8 p-6 md:p-10 max-w-[1440px] mx-auto">
        <div className="relative overflow-hidden bg-[#131b2e] rounded-2xl p-8 text-white">
          <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,rgba(211,228,254,0.08),transparent)] pointer-events-none" />
          <div className="relative">
            <p className="text-[#86f2e4] text-xs font-bold uppercase tracking-widest mb-2">Welcome to Rexive</p>
            <h2 className="text-2xl font-serif font-bold tracking-tight mb-3">
              Discover venues &amp; fellowships<br />matched to your research.
            </h2>
            <p className="text-slate-400 text-sm mb-6 max-w-md leading-relaxed">
              Set up your research profile and we'll rank 1,700+ conferences, journals, and grants by relevance to your work.
            </p>
            <button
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
            <div key={card.title} onClick={() => navigate(card.to)} className="bg-white border border-[#c6c6cd] rounded-xl p-5 cursor-pointer hover:shadow-md hover:border-[#006a61]/50 transition-all group">
              <p className="text-2xl mb-3">{card.icon}</p>
              <h3 className="text-sm font-serif font-bold text-[#0b1c30] mb-1 group-hover:text-[#006a61] transition-colors">{card.title}</h3>
              <p className="text-[11px] text-slate-500">{card.desc}</p>
            </div>
          ))}
        </div>
      </div>
    );
  }

  // Handle click for items
  const handleItemClick = (item: DiscoverItem) => {
    if (item.item_type.startsWith('venue_')) navigate(`/venues/${item.item_id}`);
    else navigate(`/fellowships/${item.item_id}`);
  };

  return (
    <div className="space-y-8 p-6 md:p-10 max-w-[1440px] mx-auto">
      {/* Page Header */}
      <header className="flex flex-col md:flex-row md:items-end justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <h2 className="text-3xl font-serif font-semibold text-[#0b1c30] tracking-tight">Dashboard</h2>
          <p className="text-sm text-slate-500 mt-2 max-w-2xl leading-relaxed">
            Your personalized academic digest. Review recommended venues, track impending deadlines, and explore new fellowship opportunities.
          </p>
        </div>
        <div className="flex items-center space-x-4 max-w-md w-full md:w-auto">
          <div className="relative w-full">
            <Search className="w-4.5 h-4.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search recommended venues..."
              className="w-full pl-10 pr-4 py-2 bg-white border border-[#c6c6cd] rounded-full text-sm text-[#0b1c30] placeholder-slate-400 focus:outline-none focus:border-[#006a61] focus:ring-2 focus:ring-[#006a61]/10 transition-all shadow-sm"
            />
          </div>
        </div>
      </header>

      {/* Grid Layout (Main Feed + Deadlines Timeline) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* Left Column: Recommended Venues + Matching Fellowships */}
        <div className="lg:col-span-8 space-y-10">
          
          <section className="space-y-5">
            <div className="flex items-center justify-between">
              <h3 className="text-xl font-serif font-semibold text-[#0b1c30] flex items-center space-x-2">
                <Sparkles className="w-5 h-5 text-[#006a61] fill-[#d3e4fe]" />
                <span>Recommended Venues</span>
              </h3>
              <button 
                onClick={() => navigate('/venues')}
                className="text-xs font-semibold text-[#006a61] hover:text-[#006f66] transition-colors"
              >
                View All
              </button>
            </div>

            {loading ? (
              <div className="h-64 bg-slate-100 rounded-xl animate-pulse"></div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Hero Recommended Card */}
                {heroVenue && (
                  <article 
                    onClick={() => handleItemClick(heroVenue)}
                    className="md:col-span-2 bg-white border border-[#c6c6cd] rounded-xl overflow-hidden hover:shadow-lg transition-all duration-300 group flex flex-col md:flex-row cursor-pointer"
                  >
                    <div className="w-full md:w-2/5 h-48 md:h-auto bg-slate-900 relative overflow-hidden shrink-0">
                      <img 
                        src="https://lh3.googleusercontent.com/aida-public/AB6AXuDZVjc5Y5lRVPUBsby7EdKw5bCEjtGVl-6eUbNrAFNFZd4gFSgLcYL3q5EMV1oQi7O0KA-mNaXKIlEiih-CTLlka0a7uNCrgtFc8C6u2gqHaOei183GQ9HyjT32II_Dqe1S9AaXADFWplxJXnrr1cthoIDOCMXAfbq9J3gEgFSA-wL8qcDMAHvPx3gzQiipC-Ga2ouMAEU8FIhm-LsrFBPs04tFECIr4rrf0QJYA8aCVNuiCBb1TzLVhesrTGDnSyVHLbDhCwxH4wI" 
                        alt="Abstract Architectural Hall" 
                        className="absolute inset-0 w-full h-full object-cover group-hover:scale-[1.03] transition-transform duration-500"
                      />
                      <div className="absolute inset-0 bg-gradient-to-t md:bg-gradient-to-r from-slate-950/20 via-transparent to-transparent"></div>
                    </div>
                    
                    <div className="p-6 flex-1 flex flex-col justify-between">
                      <div>
                        <div className="flex justify-between items-start mb-3.5">
                          <span className="bg-[#e5eeff] text-[#0b1c30] px-2.5 py-1 rounded text-[10px] font-bold tracking-wider uppercase border border-[#c6c6cd]/40">
                            {heroVenue.item_type === 'venue_conference' ? 'Conference' : 'Journal'}
                          </span>
                        </div>
                        
                        <h4 className="text-lg font-serif font-bold text-[#0b1c30] leading-snug mb-2 group-hover:text-[#006a61] transition-colors line-clamp-2">
                          {heroVenue.title}
                        </h4>
                        <p className="text-xs text-slate-500 leading-relaxed mb-4 line-clamp-3">
                          {heroVenue.subtitle}
                        </p>
                        
                        {typeof heroVenue.meta?.domain === 'string' && heroVenue.meta.domain && (
                          <div className="flex flex-wrap gap-1.5 mb-2">
                            <span className="bg-slate-100 text-slate-600 text-[10px] px-2 py-0.5 rounded">
                              #{heroVenue.meta.domain}
                            </span>
                          </div>
                        )}
                      </div>
                      
                      {heroVenue.deadline && (
                        <div className="flex items-center justify-between border-t border-slate-100 pt-3.5 mt-4">
                          <span className="text-xs font-bold text-[#006a61] bg-[#86f2e4]/15 px-2 py-0.5 rounded">
                            Deadline: {new Date(heroVenue.deadline).toLocaleDateString()}
                          </span>
                        </div>
                      )}
                    </div>
                  </article>
                )}

                {/* Standard recommended card list */}
                {standardRecommendations.map(venue => (
                  <article 
                    key={venue.item_id} 
                    onClick={() => handleItemClick(venue)}
                    className="bg-white border border-[#c6c6cd] rounded-xl p-5 hover:border-[#006a61]/50 hover:shadow-md transition-all duration-300 relative group flex flex-col justify-between cursor-pointer"
                  >
                    <div className="flex justify-between items-start mb-4">
                      <span className="text-xs font-semibold text-slate-400 uppercase tracking-wide">
                        {venue.item_type === 'venue_conference' ? 'Conference' : 'Journal'}
                      </span>
                    </div>
                    
                    <div className="space-y-2">
                      <h4 className="text-sm font-serif font-bold text-[#0b1c30] line-clamp-2 leading-snug group-hover:text-[#006a61] transition-colors">
                        {venue.title}
                      </h4>
                      <p className="text-xs text-slate-500 line-clamp-2 leading-relaxed">
                        {venue.subtitle}
                      </p>
                    </div>

                    <div className="mt-5 pt-3.5 border-t border-slate-100 flex items-center justify-between text-[11px] font-semibold text-[#0b1c30]">
                      <span className="text-slate-400 font-normal">
                        {venue.deadline ? new Date(venue.deadline).toLocaleDateString() : 'Year-round'}
                      </span>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>

          {/* Section: Fellowship Matches */}
          <section className="space-y-5">
            <div className="flex items-center justify-between">
              <h3 className="text-xl font-serif font-semibold text-[#0b1c30] flex items-center space-x-2">
                <Award className="w-5 h-5 text-[#006a61]" />
                <span>Fellowship Matches</span>
              </h3>
              
              <div className="flex space-x-1.5">
                <button 
                  onClick={prevFellowship}
                  className="w-8 h-8 rounded-lg border border-[#c6c6cd] flex items-center justify-center hover:bg-slate-100 text-slate-700 active:scale-95 transition-all"
                >
                  <ChevronLeft className="w-4 h-4" />
                </button>
                <button 
                  onClick={nextFellowship}
                  className="w-8 h-8 rounded-lg border border-[#c6c6cd] flex items-center justify-center hover:bg-slate-100 text-slate-700 active:scale-95 transition-all"
                >
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              {visibleFellowships.map((fellow) => (
                <a 
                  key={fellow.item_id}
                  onClick={(e) => {
                    e.preventDefault();
                    handleItemClick(fellow);
                  }}
                  className="block bg-white border border-[#c6c6cd]/80 hover:border-[#006a61] p-4.5 rounded-xl hover:shadow-md transition-all group cursor-pointer"
                >
                  <div className="w-10 h-10 rounded-lg bg-[#eff4ff] flex items-center justify-center mb-3.5">
                    {getFellowshipIcon(fellow.title)}
                  </div>
                  
                  <h5 className="text-xs font-serif font-semibold text-[#0b1c30] mb-1 group-hover:text-[#006a61] transition-all line-clamp-1">
                    {fellow.title}
                  </h5>
                  <p className="text-[11px] text-slate-400 mb-3 block truncate">
                    {fellow.subtitle}
                  </p>
                  
                  <div className="flex items-center text-xs font-bold text-[#0b1c30] pt-2 border-t border-slate-50">
                    <DollarSign className="w-3.5 h-3.5 text-slate-400 mr-0.5 shrink-0" />
                    <span>Funding Opportunity</span>
                  </div>
                </a>
              ))}
              {visibleFellowships.length === 0 && !loading && (
                <p className="text-xs text-slate-500">No fellowship matches found.</p>
              )}
            </div>
          </section>

        </div>

        {/* Right Column: Deadlines Stack */}
        <div className="lg:col-span-4 select-none">
          <div className="bg-white border border-[#c6c6cd] rounded-xl p-6 shadow-sm space-y-6">
            <div className="flex items-center justify-between pb-4 border-b border-slate-100">
              <h3 className="text-base font-serif font-bold text-[#0b1c30]">Closing Soon</h3>
              <button 
                className="text-slate-400 hover:text-[#0b1c30] transition-colors p-1 rounded-full hover:bg-slate-100"
              >
                <MoreHorizontal className="w-5 h-5" />
              </button>
            </div>

            {loading ? (
              <div className="space-y-4">
                <div className="h-10 bg-slate-100 rounded-md animate-pulse"></div>
                <div className="h-10 bg-slate-100 rounded-md animate-pulse"></div>
              </div>
            ) : (
              <div className="relative border-l border-slate-200 ml-1.5 space-y-7 pb-2">
                {closing.slice(0, 5).map((dl) => {
                  const now = Date.now();
                  const d = new Date(dl.deadline!);
                  const daysLeft = Math.ceil((d.getTime() - now) / 86400000);
                  
                  const isUrgent = daysLeft < 7;
                  const isWarning = daysLeft >= 7 && daysLeft < 14;
                  
                  const dotColor = isUrgent ? 'bg-rose-500' : isWarning ? 'bg-amber-500' : 'bg-teal-600';
                  const badgeStyle = isUrgent
                    ? 'bg-rose-100 text-rose-700'
                    : isWarning
                      ? 'bg-amber-100 text-amber-800'
                      : 'bg-[#e5eeff] text-[#006a61]';

                  return (
                    <div key={dl.item_id} className="relative pl-6 group cursor-pointer" onClick={() => handleItemClick(dl)}>
                      <div className={`absolute -left-1.5 top-1 w-3.5 h-3.5 rounded-full ring-4 ring-white ${dotColor} transition-transform group-hover:scale-110`}></div>
                      
                      <div className="mb-1 flex flex-wrap items-center gap-1.5">
                        <span className={`text-[11px] font-semibold uppercase ${
                          isUrgent ? 'text-rose-600' : isWarning ? 'text-amber-600' : 'text-slate-500'
                        }`}>
                          {d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })}
                        </span>
                        <span className={`text-[9px] px-1.5 py-0.5 rounded-full font-bold uppercase tracking-wide shrink-0 ${badgeStyle}`}>
                          {dl.item_type.startsWith('venue') ? 'Venue' : 'Grant'}
                        </span>
                      </div>
                      
                      <h4 className="text-xs font-serif font-bold text-[#0b1c30] leading-tight group-hover:text-teal-600 transition-colors line-clamp-1">
                        {dl.title}
                      </h4>
                      <p className="text-[11px] text-slate-400 mt-0.5 line-clamp-1">
                        {dl.subtitle}
                      </p>
                    </div>
                  );
                })}
              </div>
            )}

            <button 
              onClick={() => navigate('/venues')}
              className="w-full mt-2 py-2.5 border border-[#c6c6cd] rounded-lg text-xs font-semibold text-[#0b1c30] hover:bg-slate-50 transition-all text-center active:scale-[0.98]"
            >
              View Full Directory
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ForYouHome;
