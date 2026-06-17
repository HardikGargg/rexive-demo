import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useParams, useNavigate } from 'react-router-dom';
import { onAuthChange, type FirebaseUser } from './firebase';
import { apiFetch } from './services/api';
import { fetchNotifications, markAllRead, subscribeToNotifications } from './services/notificationService';

import Login from './components/auth/Login';
import OnboardingWizard from './components/auth/OnboardingWizard';
import Sidebar from './components/layout/Sidebar';
import Header from './components/layout/Header';
import ForYouHome from './components/home/ForYouHome';
import VenuesBrowse from './components/venues/VenuesBrowse';
import VenueDashboard from './components/venues/VenueDashboard';
import FollowedVenuesPage from './components/venues/FollowedVenuesPage';
import FollowedGrantsPage from './components/fellowships/FollowedGrantsPage';
import FellowshipsBrowse from './components/fellowships/FellowshipsBrowse';
import FellowshipDetail from './components/fellowships/FellowshipDetail';
import ProfileView from './components/profile/ProfileView';
import SettingsView from './components/profile/SettingsView';
import IngestionAdmin from './components/admin/IngestionAdmin';

import type { RexiveUser, UserProfile, Notification } from './types';

// Admin gate: emails in VITE_ADMIN_EMAILS (comma-separated). Empty = open in dev,
// mirroring the server's ADMIN_EMAILS behaviour.
const ADMIN_EMAILS = (import.meta.env.VITE_ADMIN_EMAILS ?? '')
  .split(',').map((s: string) => s.trim().toLowerCase()).filter(Boolean);

const isAdminEmail = (email: string | null | undefined): boolean =>
  ADMIN_EMAILS.length === 0 || (!!email && ADMIN_EMAILS.includes(email.toLowerCase()));

// ─── Protected layout ────────────────────────────────────────────────────────
const AppLayout: React.FC<{
  rexUser: RexiveUser;
  profile: UserProfile | null;
  notifications: Notification[];
  isAdmin: boolean;
  onMarkAllRead: () => void;
  onProfileUpdate: () => void;
  onSignOut: () => void;
}> = ({ rexUser, profile, notifications, isAdmin, onMarkAllRead, onProfileUpdate, onSignOut }) => {
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = React.useState(false);

  const handleVenueClick = (id: string) => navigate(`/venues/${id}`);
  const hasProfile = !!profile?.has_vector;

  return (
    <div className="flex min-h-screen bg-page">
      <Sidebar
        dbUserId={rexUser.user_id}
        isAdmin={isAdmin}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        onVenueClick={handleVenueClick}
        onSignOut={onSignOut}
      />
      <div className="md:ml-72 flex-1 flex flex-col min-h-screen bg-page overflow-x-hidden">
        <Header notifications={notifications} onMarkAllRead={onMarkAllRead} onMenuClick={() => setSidebarOpen(true)} />
        <main className="flex-1 p-4 md:p-8 max-w-6xl w-full mx-auto bg-page overflow-x-hidden">
          <Routes>
            <Route path="/" element={
              <ForYouHome dbUserId={rexUser.user_id} hasProfile={hasProfile} profile={profile} />
            } />
            <Route path="/venues" element={<VenuesBrowse dbUserId={rexUser.user_id} hasProfile={hasProfile} />} />
            <Route path="/venues/:id" element={<VenueDashboardPage dbUserId={rexUser.user_id} />} />
            <Route path="/followed-venues" element={<FollowedVenuesPage dbUserId={rexUser.user_id} />} />
            <Route path="/followed-grants" element={<FollowedGrantsPage dbUserId={rexUser.user_id} />} />
            <Route path="/fellowships" element={<FellowshipsBrowse dbUserId={rexUser.user_id} hasProfile={hasProfile} />} />
            <Route path="/fellowships/:id" element={<FellowshipDetailPage dbUserId={rexUser.user_id} />} />
            <Route path="/profile" element={<ProfileView user={rexUser} profile={profile} />} />
            <Route path="/settings" element={
              <SettingsView user={rexUser} profile={profile} onProfileUpdate={onProfileUpdate} onSignOut={onSignOut} />
            } />
            {isAdmin && <Route path="/admin/ingestion" element={<IngestionAdmin />} />}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </div>
  );
};

const VenueDashboardPage: React.FC<{ dbUserId: number }> = ({ dbUserId }) => {
  const { id } = useParams<{ id: string }>();
  return <VenueDashboard venueId={id!} dbUserId={dbUserId} />;
};

const FellowshipDetailPage: React.FC<{ dbUserId: number }> = ({ dbUserId }) => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  return <FellowshipDetail fellowshipId={id!} dbUserId={dbUserId} onBack={() => navigate('/fellowships')} />;
};

// ─── Root App ─────────────────────────────────────────────────────────────────
const App: React.FC = () => {
  useEffect(() => {
    document.documentElement.classList.remove('dark');
  }, []);

  const [firebaseUser, setFirebaseUser] = useState<FirebaseUser | null | undefined>(undefined); // undefined = loading
  const [rexUser,      setRexUser]      = useState<RexiveUser | null>(null);
  const [profile,      setProfile]      = useState<UserProfile | null>(null);
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [needsOnboarding, setNeedsOnboarding] = useState(false);
  const [syncLoading,  setSyncLoading]  = useState(false);
  const [syncError,    setSyncError]    = useState<string | null>(null);

  // Firebase auth state
  useEffect(() => {
    return onAuthChange(user => {
      setFirebaseUser(user);
      if (!user) { setRexUser(null); setProfile(null); setNeedsOnboarding(false); setSyncError(null); }
    });
  }, []);

  // Sync to Supabase when Firebase user changes
  useEffect(() => {
    if (!firebaseUser) return;
    setSyncLoading(true);
    setSyncError(null);
    apiFetch('/api/v1/auth/sync', {
      method: 'POST',
      body: JSON.stringify({
        displayName: firebaseUser.displayName,
        email:       firebaseUser.email,
        photoUrl:    firebaseUser.photoURL,
      }),
    })
      .then(res => {
        if (!res.ok) throw new Error(`Server error ${res.status}`);
        return res.json();
      })
      .then((data: { user: RexiveUser; needs_onboarding: boolean }) => {
        setRexUser(data.user);
        setNeedsOnboarding(data.needs_onboarding);
      })
      .catch((err: Error) => setSyncError(err.message ?? 'Could not reach server. Is it running?'))
      .finally(() => setSyncLoading(false));
  }, [firebaseUser]);

  // Load profile when we have a user
  const loadProfile = () => {
    if (!rexUser) return;
    apiFetch('/api/v1/profile')
      .then(res => res.ok ? res.json() : null)
      .then(setProfile)
      .catch(console.error);
  };

  useEffect(() => { loadProfile(); }, [rexUser]);

  // Notifications
  useEffect(() => {
    if (!rexUser) return;
    fetchNotifications(rexUser.user_id).then(setNotifications).catch(console.error);

    const channel = subscribeToNotifications(rexUser.user_id, (n) => {
      setNotifications(prev => [n, ...prev]);
    });
    return () => { channel.unsubscribe(); };
  }, [rexUser]);

  const handleMarkAllRead = async () => {
    if (!rexUser) return;
    await markAllRead(rexUser.user_id);
    setNotifications(prev => prev.map(n => ({ ...n, is_read: true })));
  };

  const handleSignOut = () => {
    setRexUser(null);
    setProfile(null);
    setFirebaseUser(null);
  };

  // ── Loading state ──
  if (firebaseUser === undefined || syncLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-page">
        <div className="flex flex-col items-center gap-4">
          <div className="w-10 h-10 bg-[#131b2e] rounded-xl flex items-center justify-center">
            <span className="text-white font-black text-xl">R</span>
          </div>
          <div className="w-6 h-6 border-2 border-slate-200 border-t-[#131b2e] rounded-full animate-spin" />
        </div>
      </div>
    );
  }

  // ── Not authenticated ──
  if (!firebaseUser || !rexUser) {
    return (
      <BrowserRouter>
        <Login onSuccess={() => {}} serverError={syncError} />
      </BrowserRouter>
    );
  }

  // ── Needs onboarding ──
  if (needsOnboarding) {
    return (
      <BrowserRouter>
        <OnboardingWizard onFinish={() => { setNeedsOnboarding(false); loadProfile(); }} />
      </BrowserRouter>
    );
  }

  // ── Authenticated ──
  return (
    <BrowserRouter>
      <AppLayout
        rexUser={rexUser}
        profile={profile}
        notifications={notifications}
        isAdmin={isAdminEmail(firebaseUser.email)}
        onMarkAllRead={handleMarkAllRead}
        onProfileUpdate={loadProfile}
        onSignOut={handleSignOut}
      />
    </BrowserRouter>
  );
};

export default App;
