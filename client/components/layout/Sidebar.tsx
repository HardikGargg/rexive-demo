import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  Home,
  BookOpen,
  Award,
  User,
  Settings,
  HelpCircle,
  LogOut,
  Atom,
  ShieldCheck,
} from 'lucide-react';
import ArchiveSection from '../venues/ArchiveSection';

interface SidebarProps {
  dbUserId: number | null;
  isAdmin?: boolean;
  onVenueClick: (venueId: string) => void;
  onSignOut?: () => void;
}

interface NavItemDef {
  id: string;
  label: string;
  to: string;
  icon: React.ElementType;
}

const NAV_ITEMS: NavItemDef[] = [
  { id: 'home',        label: 'For You',      to: '/',            icon: Home      },
  { id: 'venues',      label: 'Venues',       to: '/venues',      icon: BookOpen  },
  { id: 'fellowships', label: 'Fellowships',  to: '/fellowships', icon: Award     },
];

const IDENTITY_ITEMS: NavItemDef[] = [
  { id: 'profile',  label: 'Profile',  to: '/profile',  icon: User     },
  { id: 'settings', label: 'Settings', to: '/settings', icon: Settings },
];

const OPERATIONS_ITEMS: NavItemDef[] = [
  { id: 'ingestion', label: 'Ingestion', to: '/admin/ingestion', icon: ShieldCheck },
];

const Sidebar: React.FC<SidebarProps> = ({ dbUserId, isAdmin, onVenueClick, onSignOut }) => {
  const navigate  = useNavigate();
  const location  = useLocation();

  const isActive = (to: string) =>
    to === '/'
      ? location.pathname === '/'
      : location.pathname.startsWith(to);

  const NavButton: React.FC<{ item: NavItemDef }> = ({ item }) => {
    const Icon   = item.icon;
    const active = isActive(item.to);
    return (
      <button
        onClick={() => navigate(item.to)}
        className={`w-full flex items-center space-x-3 px-4 py-3 rounded-lg transition-all duration-200 group text-left ${
          active
            ? 'bg-[#d3e4fe] text-[#0b1c30] font-semibold shadow-sm'
            : 'text-[#7c839b] hover:bg-white/5 hover:text-white'
        }`}
      >
        <Icon
          className={`w-5 h-5 flex-shrink-0 transition-transform duration-200 group-hover:scale-105 ${
            active ? 'text-[#0b1c30]' : 'text-[#7c839b] group-hover:text-white'
          }`}
        />
        <span className="text-sm font-medium tracking-tight">{item.label}</span>
      </button>
    );
  };

  return (
    <aside className="fixed left-0 top-0 h-screen w-64 bg-[#131b2e] text-[#7c839b] flex flex-col py-6 border-r border-white/10 z-50 overflow-y-auto">

      {/* Logo / Branding */}
      <div
        onClick={() => navigate('/')}
        className="px-6 pb-8 flex items-center space-x-3 cursor-pointer group"
      >
        <div className="w-9 h-9 bg-white rounded-full flex items-center justify-center overflow-hidden shrink-0 shadow-sm border border-white/10">
          <Atom className="w-5 h-5 text-[#131b2e] stroke-[2.5]" />
        </div>
        <div>
          <h1 className="text-base font-serif font-extrabold text-white leading-tight tracking-wide">
            Rexive
          </h1>
          <p className="text-[10px] uppercase font-semibold text-slate-400 select-none">
            Research Portal
          </p>
        </div>
      </div>

      {/* Main nav */}
      <nav className="flex-1 flex flex-col px-3 space-y-1">
        {/* Discovery group */}
        <p className="px-4 text-[10px] font-bold text-slate-600 uppercase tracking-[0.18em] mb-2 mt-1 select-none">
          Discovery
        </p>
        {NAV_ITEMS.map(item => <NavButton key={item.id} item={item} />)}

        {/* Saved venues via ArchiveSection */}
        <div className="pt-2">
          <ArchiveSection dbUserId={dbUserId} onVenueClick={onVenueClick} />
        </div>

        {/* Identity group */}
        <p className="px-4 text-[10px] font-bold text-slate-600 uppercase tracking-[0.18em] mb-2 mt-5 select-none">
          Identity
        </p>
        {IDENTITY_ITEMS.map(item => <NavButton key={item.id} item={item} />)}

        {/* Operations group (admin only) */}
        {isAdmin && (
          <>
            <p className="px-4 text-[10px] font-bold text-slate-600 uppercase tracking-[0.18em] mb-2 mt-5 select-none">
              Operations
            </p>
            {OPERATIONS_ITEMS.map(item => <NavButton key={item.id} item={item} />)}
          </>
        )}
      </nav>

      {/* Footer actions */}
      <div className="mt-auto px-3 pt-4 border-t border-slate-800/60 space-y-1">
        <button
          onClick={() => window.open('mailto:support@rexive.io', '_blank')}
          className="w-full flex items-center space-x-3 px-4 py-2.5 rounded-lg text-slate-400 hover:bg-white/5 hover:text-white transition-all text-left"
        >
          <HelpCircle className="w-4 h-4" />
          <span className="text-xs">Help Center</span>
        </button>

        {onSignOut && (
          <button
            onClick={onSignOut}
            className="w-full flex items-center space-x-3 px-4 py-2.5 rounded-lg text-slate-400 hover:bg-red-500/10 hover:text-red-400 transition-all text-left"
          >
            <LogOut className="w-4 h-4" />
            <span className="text-xs">Log Out</span>
          </button>
        )}
      </div>
    </aside>
  );
};

export default Sidebar;
