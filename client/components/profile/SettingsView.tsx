import React, { useState, useEffect } from 'react';
import { apiFetch } from '../../services/api';
import { signOutUser } from '../../firebase';
import type { RexiveUser, UserProfile } from '../../types';

const DOMAINS = [
  'Computer Science', 'Electrical Engineering', 'Mechanical Engineering',
  'Physics', 'Mathematics', 'Biology', 'Chemistry', 'Materials Science',
  'Medicine / Health Sciences', 'Economics', 'Social Sciences',
  'Environmental Science', 'Data Science / AI', 'Interdisciplinary',
];

interface SettingsViewProps {
  user: RexiveUser;
  profile: UserProfile | null;
  onProfileUpdate: () => void;
  onSignOut: () => void;
}

const SettingsView: React.FC<SettingsViewProps> = ({ user, profile, onProfileUpdate, onSignOut }) => {
  const [domain,      setDomain]      = useState(profile?.academic_background ?? '');
  const [statement,   setStatement]   = useState(profile?.current_research_problem ?? '');
  const [interests,   setInterests]   = useState(profile?.research_interests ?? '');
  const [loading,     setLoading]     = useState(false);
  const [saved,       setSaved]       = useState(false);
  const [error,       setError]       = useState<string | null>(null);

  useEffect(() => {
    if (profile) {
      setDomain(profile.academic_background ?? '');
      setStatement(profile.current_research_problem ?? '');
      setInterests(profile.research_interests ?? '');
    }
  }, [profile]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!domain) { setError('Please select a research domain.'); return; }
    setLoading(true);
    setError(null);
    setSaved(false);
    try {
      const res = await apiFetch('/api/v1/profile', {
        method: 'PUT',
        body: JSON.stringify({
          academic_background:      domain,
          current_research_problem: statement,
          research_interests:       interests,
          bio:                      statement,
        }),
      });
      if (!res.ok) { const d = await res.json(); throw new Error(d.detail ?? 'Save failed'); }
      setSaved(true);
      onProfileUpdate();
      setTimeout(() => setSaved(false), 3000);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSignOut = async () => {
    await signOutUser();
    onSignOut();
  };

  return (
    <div className="max-w-2xl space-y-8">
      <div>
        <h2 className="text-2xl font-black text-black dark:text-white tracking-tight">Settings</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">Update your research profile to refine personalised recommendations.</p>
      </div>

      {/* Account info */}
      <div className="bg-white dark:bg-neutral-900 border border-slate-100 dark:border-neutral-800 rounded-2xl p-6">
        <p className="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-4">Account</p>
        <div className="flex items-center gap-4">
          {user.avatar_url ? (
            <img src={user.avatar_url} alt={user.name} className="w-12 h-12 rounded-full border border-slate-200 dark:border-neutral-700" />
          ) : (
            <div className="w-12 h-12 rounded-full bg-black dark:bg-zinc-800 flex items-center justify-center text-white font-black text-lg">
              {user.name.charAt(0).toUpperCase()}
            </div>
          )}
          <div>
            <p className="font-black text-sm text-black dark:text-white">{user.name}</p>
            <p className="text-xs text-slate-500 dark:text-slate-400">{user.email}</p>
          </div>
        </div>
      </div>

      {/* Research profile form */}
      <form onSubmit={handleSave} className="bg-white dark:bg-neutral-900 border border-slate-100 dark:border-neutral-800 rounded-2xl p-6 space-y-5">
        <p className="text-[10px] font-black uppercase tracking-widest text-slate-400">Research Profile</p>

        <div>
          <label className="block text-[10px] font-black uppercase tracking-widest text-slate-400 mb-2">Research Domain</label>
          <select value={domain} onChange={e => setDomain(e.target.value)}
            className="w-full bg-white dark:bg-neutral-900 border border-slate-200 dark:border-neutral-800 rounded-xl px-4 py-3 text-sm text-slate-800 dark:text-white focus:outline-none focus:border-black dark:focus:border-white transition-colors">
            <option value="">Select your primary domain…</option>
            {DOMAINS.map(d => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>

        <div>
          <label className="block text-[10px] font-black uppercase tracking-widest text-slate-400 mb-2">Research Statement</label>
          <textarea value={statement} onChange={e => setStatement(e.target.value)} rows={4}
            placeholder="Describe your current research focus…"
            className="w-full bg-white dark:bg-neutral-900 border border-slate-200 dark:border-neutral-800 rounded-xl px-4 py-3 text-sm text-slate-800 dark:text-white focus:outline-none focus:border-black dark:focus:border-white transition-colors placeholder-slate-300 dark:placeholder-neutral-600 resize-none" />
        </div>

        <div>
          <label className="block text-[10px] font-black uppercase tracking-widest text-slate-400 mb-2">Research Interests (comma-separated)</label>
          <input value={interests} onChange={e => setInterests(e.target.value)}
            placeholder="e.g. machine learning, climate change, protein folding"
            className="w-full bg-white dark:bg-neutral-900 border border-slate-200 dark:border-neutral-800 rounded-xl px-4 py-3 text-sm text-slate-800 dark:text-white focus:outline-none focus:border-black dark:focus:border-white transition-colors placeholder-slate-300 dark:placeholder-neutral-600" />
        </div>

        {error   && <p className="text-xs text-red-500 font-medium">{error}</p>}
        {saved   && <p className="text-xs text-emerald-600 dark:text-emerald-400 font-semibold">✓ Profile saved and embedding updated.</p>}

        <button type="submit" disabled={loading || !domain}
          className="px-6 py-3 bg-black dark:bg-white text-white dark:text-black font-black text-xs uppercase tracking-widest rounded-xl hover:bg-zinc-800 dark:hover:bg-slate-200 transition-all shadow-md disabled:opacity-40">
          {loading ? 'Saving…' : 'Save Profile'}
        </button>
      </form>

      {/* Sign out */}
      <div className="border-t border-slate-100 dark:border-neutral-800 pt-6">
        <button onClick={handleSignOut}
          className="text-red-500 hover:text-red-700 font-black text-xs uppercase tracking-widest transition-colors">
          Sign Out
        </button>
      </div>
    </div>
  );
};

export default SettingsView;
