import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import ArchiveSection from '../venues/ArchiveSection';

interface SidebarProps {
  dbUserId: number | null;
  onVenueClick: (venueId: string) => void;
}

const NavItem: React.FC<{
  label: string;
  to: string;
  icon: React.ReactNode;
}> = ({ label, to, icon }) => {
  const navigate = useNavigate();
  const location = useLocation();
  const active = location.pathname === to || (to !== '/' && location.pathname.startsWith(to));

  return (
    <button
      onClick={() => navigate(to)}
      className={`flex items-center space-x-3 w-full px-4 py-2.5 rounded transition-all duration-200 group ${
        active
          ? 'bg-black dark:bg-zinc-800 text-white shadow-md'
          : 'text-slate-500 hover:bg-white dark:hover:bg-neutral-800 hover:text-black dark:hover:text-white border border-transparent hover:border-slate-200 dark:hover:border-neutral-700'
      }`}
    >
      <span className={`w-5 h-5 flex-shrink-0 ${active ? 'text-white' : 'text-slate-400 group-hover:text-black dark:group-hover:text-white'}`}>
        {icon}
      </span>
      <span className="text-[13px] font-semibold tracking-tight uppercase">{label}</span>
    </button>
  );
};

const HomeIcon = () => (
  <svg fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" /></svg>
);
const VenueIcon = () => (
  <svg fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" /></svg>
);
const FellowshipIcon = () => (
  <svg fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 14l9-5-9-5-9 5 9 5z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 14l6.16-3.422A12.083 12.083 0 0121 12.75V17.25a2.25 2.25 0 01-2.25 2.25h-.5M12 14l-6.16-3.422A12.083 12.083 0 003 12.75V17.25A2.25 2.25 0 005.25 19.5h.5M12 14v7.5" /></svg>
);
const ProfileIcon = () => (
  <svg fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" /></svg>
);
const SettingsIcon = () => (
  <svg fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" /></svg>
);

const Sidebar: React.FC<SidebarProps> = ({ dbUserId, onVenueClick }) => {
  const navigate = useNavigate();

  return (
    <aside className="fixed left-0 top-0 h-screen w-64 bg-white dark:bg-black border-r border-slate-100 dark:border-neutral-900 flex flex-col p-6 z-50 transition-colors duration-200 overflow-y-auto">
      {/* Logo */}
      <div
        onClick={() => navigate('/')}
        className="mb-12 px-2 flex items-center space-x-3 cursor-pointer group"
      >
        <div className="w-8 h-8 bg-black dark:bg-zinc-700 rounded flex items-center justify-center text-white font-black text-xl leading-none group-hover:bg-zinc-700 dark:group-hover:bg-zinc-500 transition-colors">
          <span className="mb-0.5">R</span>
        </div>
        <h1 className="text-xl font-extrabold tracking-tighter text-black dark:text-white uppercase group-hover:text-zinc-600 dark:group-hover:text-zinc-400 transition-colors">
          Rex<span className="text-zinc-500 font-black group-hover:text-black dark:group-hover:text-white">ive</span>
        </h1>
      </div>

      <nav className="flex-1 space-y-8">
        {/* Discovery */}
        <div>
          <p className="px-4 text-[10px] font-bold text-slate-300 dark:text-slate-700 uppercase tracking-[0.2em] mb-4">
            Discovery
          </p>
          <div className="space-y-1">
            <NavItem label="For You"      to="/"             icon={<HomeIcon />} />
            <NavItem label="Venues"       to="/venues"       icon={<VenueIcon />} />
            <NavItem label="Fellowships"  to="/fellowships"  icon={<FellowshipIcon />} />
          </div>

          <ArchiveSection dbUserId={dbUserId} onVenueClick={onVenueClick} />
        </div>

        {/* Identity */}
        <div>
          <p className="px-4 text-[10px] font-bold text-slate-300 dark:text-slate-700 uppercase tracking-[0.2em] mb-4">
            Identity
          </p>
          <div className="space-y-1">
            <NavItem label="Profile"  to="/profile"  icon={<ProfileIcon />} />
            <NavItem label="Settings" to="/settings" icon={<SettingsIcon />} />
          </div>
        </div>
      </nav>
    </aside>
  );
};

export default Sidebar;
