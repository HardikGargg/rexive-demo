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
  X,
} from 'lucide-react';
import ArchiveSection from '../venues/ArchiveSection';
import GrantsArchiveSection from '../fellowships/GrantsArchiveSection';

interface SidebarProps {
  dbUserId: number | null;
  isAdmin?: boolean;
  isOpen: boolean;
  onClose: () => void;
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
  { id: 'home',        label: 'Home',         to: '/',            icon: Home      },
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

const Sidebar: React.FC<SidebarProps> = ({ dbUserId, isAdmin, isOpen, onClose, onVenueClick, onSignOut }) => {
  const navigate  = useNavigate();
  const location  = useLocation();

  const isActive = (to: string) =>
    to === '/'
      ? location.pathname === '/'
      : location.pathname.startsWith(to);

  const handleNav = (to: string) => {
    navigate(to);
    onClose(); // close drawer on mobile after navigation
  };

  const NavButton: React.FC<{ item: NavItemDef }> = ({ item }) => {
    const Icon   = item.icon;
    const active = isActive(item.to);
    return (
      <button
        onClick={() => handleNav(item.to)}
        className={`w-full flex items-center space-x-3 px-4 py-3 rounded-lg transition-all duration-200 group text-left ${
          active
            ? 'bg-[#d3e4fe] text-[#0b1c30] font-medium shadow-sm'
            : 'text-slate-200 hover:bg-[#d3e4fe]/10 hover:text-white'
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
    <>
      {/* Mobile backdrop overlay */}
      {isOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-40 md:hidden"
          onClick={onClose}
        />
      )}

      <aside
        className={`fixed left-0 top-0 h-screen w-72 bg-[#131b2e] text-[#7c839b] flex flex-col py-6 border-r border-[#c6c6cd]/25 z-50 overflow-y-auto transition-transform duration-300 ease-in-out
          ${isOpen ? 'translate-x-0' : '-translate-x-full'}
          md:translate-x-0`}
      >

        {/* Logo / Branding */}
        <div
          onClick={() => handleNav('/')}
          className="px-6 pb-8 flex items-center justify-between cursor-pointer group"
        >
          <div className="flex items-center space-x-3">
            <div className="w-9 h-9 bg-white rounded-full flex items-center justify-center overflow-hidden shrink-0 shadow-sm border border-[#c6c6cd]/10">
              <Atom className="w-5.5 h-5.5 text-[#131b2e] stroke-[2.5]" />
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
          {/* Close button — mobile only */}
          <button
            onClick={e => { e.stopPropagation(); onClose(); }}
            className="md:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/10 transition-colors"
            aria-label="Close menu"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Main nav */}
        <nav className="flex-1 flex flex-col px-3 space-y-1.5">
          {/* Discovery group */}
          <p className="px-4 text-[10px] font-bold text-slate-400 uppercase tracking-[0.18em] mb-2 mt-1 select-none">
            Discovery
          </p>
          {NAV_ITEMS.map(item => <NavButton key={item.id} item={item} />)}

          {/* Saved venues via ArchiveSection */}
          <div className="pt-2 pb-2">
            <ArchiveSection dbUserId={dbUserId} onVenueClick={(id) => { onVenueClick(id); onClose(); }} />
          </div>

          {/* Saved grants via GrantsArchiveSection */}
          <div className="pt-0 pb-2">
            <GrantsArchiveSection dbUserId={dbUserId} />
          </div>

          {/* Identity group */}
          <p className="px-4 text-[10px] font-bold text-slate-400 uppercase tracking-[0.18em] mb-2 mt-5 select-none">
            Identity
          </p>
          {IDENTITY_ITEMS.map(item => <NavButton key={item.id} item={item} />)}

          {isAdmin && (
            <>
              <p className="px-4 text-[10px] font-bold text-slate-400 uppercase tracking-[0.18em] mb-2 mt-5 select-none">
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
            className="w-full flex items-center space-x-3 px-4 py-2.5 rounded-lg text-slate-400 hover:bg-[#d3e4fe]/10 hover:text-white transition-all text-left"
          >
            <HelpCircle className="w-4.5 h-4.5" />
            <span className="text-xs">Help Center</span>
          </button>

          {onSignOut && (
            <button
              onClick={onSignOut}
              className="w-full flex items-center space-x-3 px-4 py-2.5 rounded-lg text-slate-400 hover:bg-red-500/10 hover:text-red-400 transition-all text-left"
            >
              <LogOut className="w-4.5 h-4.5" />
              <span className="text-xs">Log Out</span>
            </button>
          )}
        </div>
      </aside>
    </>
  );
};

export default Sidebar;
