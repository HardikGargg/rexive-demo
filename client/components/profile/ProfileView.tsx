import React from 'react';
import { useNavigate } from 'react-router-dom';
import type { RexiveUser, UserProfile } from '../../types';

interface ProfileViewProps {
  user: RexiveUser;
  profile: UserProfile | null;
}

const ProfileView: React.FC<ProfileViewProps> = ({ user, profile }) => {
  const navigate = useNavigate();

  return (
    <div className="max-w-2xl space-y-6">
      {/* Avatar + name */}
      <div className="flex items-center gap-5">
        {user.avatar_url ? (
          <img src={user.avatar_url} alt={user.name} className="w-16 h-16 rounded-full border-2 border-slate-200 dark:border-neutral-700" />
        ) : (
          <div className="w-16 h-16 rounded-full bg-black dark:bg-zinc-800 flex items-center justify-center text-white font-black text-2xl">
            {user.name.charAt(0).toUpperCase()}
          </div>
        )}
        <div>
          <h2 className="text-xl font-black text-black dark:text-white tracking-tight">{user.name}</h2>
          <p className="text-sm text-slate-500 dark:text-slate-400">{user.email}</p>
          <span className="inline-block mt-1 text-[10px] font-black uppercase tracking-widest px-2 py-0.5 bg-slate-100 dark:bg-neutral-800 text-slate-500 dark:text-slate-400 rounded-lg">
            {user.role}
          </span>
        </div>
      </div>

      {/* Research profile */}
      {profile ? (
        <div className="bg-white dark:bg-neutral-900 border border-slate-100 dark:border-neutral-800 rounded-2xl p-6 space-y-4">
          <div className="flex items-center justify-between">
            <p className="text-[10px] font-black uppercase tracking-widest text-slate-400">Research Profile</p>
            {profile.has_vector && (
              <span className="text-[9px] font-black text-emerald-600 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-800 bg-emerald-50 dark:bg-emerald-900/20 px-1.5 py-0.5 rounded uppercase tracking-widest">
                ✓ Profile active
              </span>
            )}
          </div>

          {profile.academic_background && (
            <div>
              <p className="text-[9px] font-black uppercase tracking-widest text-slate-400 mb-1">Domain</p>
              <p className="text-sm text-slate-800 dark:text-slate-200">{profile.academic_background}</p>
            </div>
          )}

          {profile.current_research_problem && (
            <div>
              <p className="text-[9px] font-black uppercase tracking-widest text-slate-400 mb-1">Research Statement</p>
              <p className="text-sm text-slate-700 dark:text-slate-300 leading-relaxed">{profile.current_research_problem}</p>
            </div>
          )}

          {profile.research_interests && (
            <div>
              <p className="text-[9px] font-black uppercase tracking-widest text-slate-400 mb-2">Interests</p>
              <div className="flex flex-wrap gap-1.5">
                {profile.research_interests.split(',').map(t => t.trim()).filter(Boolean).map(t => (
                  <span key={t} className="text-[11px] bg-violet-50 dark:bg-violet-900/20 border border-violet-200 dark:border-violet-700 text-violet-700 dark:text-violet-300 px-2.5 py-1 rounded-lg font-semibold">
                    {t}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      ) : (
        <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-100 dark:border-amber-800/40 rounded-2xl p-6">
          <p className="text-sm font-semibold text-amber-700 dark:text-amber-400 mb-3">
            Your research profile is incomplete. Complete it to get personalised recommendations.
          </p>
          <button
            onClick={() => navigate('/settings')}
            className="px-5 py-2.5 bg-black dark:bg-white text-white dark:text-black font-black text-xs uppercase tracking-widest rounded-xl hover:bg-zinc-800 transition-all"
          >
            Complete Profile →
          </button>
        </div>
      )}
    </div>
  );
};

export default ProfileView;
