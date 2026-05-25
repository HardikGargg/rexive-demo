import React, { useState, useRef, useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import type { Notification } from '../../types';

interface HeaderProps {
  notifications: Notification[];
  onMarkAllRead: () => void;
}

const TAB_LABELS: Record<string, string> = {
  '/':            'For You',
  '/venues':      'Venues',
  '/fellowships': 'Fellowships',
  '/profile':     'Profile',
  '/settings':    'Settings',
};

const Header: React.FC<HeaderProps> = ({ notifications, onMarkAllRead }) => {
  const location = useLocation();
  const [showNotifications, setShowNotifications] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  const label =
    TAB_LABELS[location.pathname] ??
    (location.pathname.startsWith('/venues/') ? 'Venue' :
     location.pathname.startsWith('/fellowships/') ? 'Fellowship' :
     'Rexive');

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setShowNotifications(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const unread = notifications.filter(n => !n.is_read);

  return (
    <header className="sticky top-0 bg-white dark:bg-slate-900 border-b border-slate-100 dark:border-slate-800 p-4 px-8 z-40 flex items-center justify-between transition-colors duration-200">
      <h2 className="text-[12px] font-black text-black dark:text-white tracking-[0.25em] uppercase">
        {label}
      </h2>

      <div className="flex items-center space-x-4">
        <div ref={dropdownRef} className="relative">
          <button
            onClick={() => setShowNotifications(v => !v)}
            className={`relative p-1.5 rounded hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors ${
              showNotifications ? 'text-black dark:text-white' : 'text-slate-300 dark:text-slate-500 hover:text-black dark:hover:text-white'
            }`}
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
            </svg>
            {unread.length > 0 && (
              <span className="absolute top-1 right-1 w-2 h-2 bg-blue-500 rounded-full border border-white dark:border-slate-900" />
            )}
          </button>

          {showNotifications && (
            <div className="absolute right-0 mt-4 w-80 bg-white dark:bg-slate-900 border border-slate-100 dark:border-slate-800 shadow-2xl rounded-lg overflow-hidden animate-rx">
              <div className="p-4 border-b border-slate-50 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/50 flex justify-between items-center">
                <span className="text-[10px] font-black uppercase tracking-widest text-black dark:text-white">Notifications</span>
                <button onClick={onMarkAllRead} className="text-[9px] font-bold text-blue-600 hover:underline">
                  Mark all read
                </button>
              </div>
              <div className="max-h-96 overflow-y-auto">
                {notifications.length === 0 ? (
                  <p className="p-6 text-center text-[11px] text-slate-400">No notifications yet.</p>
                ) : (
                  notifications.map(n => (
                    <div
                      key={n.notification_id}
                      className={`p-4 border-b border-slate-50 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors flex gap-3 ${
                        !n.is_read ? 'bg-blue-50/20 dark:bg-blue-900/10' : ''
                      }`}
                    >
                      <div className={`w-2 h-2 rounded-full mt-1.5 flex-shrink-0 ${!n.is_read ? 'bg-blue-500' : 'bg-slate-200 dark:bg-slate-700'}`} />
                      <div className="flex-1">
                        <p className="text-[12px] text-slate-800 dark:text-slate-200 font-medium leading-tight mb-1">{n.message}</p>
                        <span className="text-[10px] text-slate-400 dark:text-slate-500 font-bold mono">
                          {new Date(n.created_at).toLocaleDateString()}
                        </span>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};

export default Header;
