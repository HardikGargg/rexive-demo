import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import type { RexiveUser, UserProfile } from '../../types';
import {
  User,
  Edit,
  Plus,
  X,
  MapPin,
  Atom,
  ChevronRight,
} from 'lucide-react';

interface ProfileViewProps {
  user: RexiveUser;
  profile: UserProfile | null;
}

const ProfileView: React.FC<ProfileViewProps> = ({ user, profile }) => {
  const navigate = useNavigate();

  const interests = profile?.research_interests
    ?.split(',')
    .map(s => s.trim())
    .filter(Boolean) ?? [];

  const roleLabel = user.role
    ? user.role.replace('_', ' ')
    : 'Researcher';

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      {/* Profile Header */}
      <section className="flex flex-col sm:flex-row items-center sm:items-start gap-6 pb-8 border-b border-slate-200">
        <div className="w-24 h-24 rounded-full overflow-hidden border border-[#c6c6cd] shrink-0 shadow-sm bg-[#131b2e] flex items-center justify-center">
          {user.avatar_url ? (
            <img src={user.avatar_url} alt={user.name} className="w-full h-full object-cover" />
          ) : (
            <span className="text-white font-serif font-extrabold text-3xl leading-none">
              {user.name.charAt(0).toUpperCase()}
            </span>
          )}
        </div>

        <div className="text-center sm:text-left space-y-2 flex-1">
          <h1 className="font-serif font-bold text-2xl text-[#0b1c30] leading-tight">
            {user.name}
          </h1>
          <p className="text-sm text-slate-500 font-medium">{user.email}</p>

          <div className="flex flex-wrap gap-2 justify-center sm:justify-start mt-1">
            <span className="inline-block text-[10px] font-bold uppercase tracking-widest px-2.5 py-1 bg-[#e5eeff] text-[#0b1c30] border border-[#d3e4fe] rounded-lg select-none">
              {roleLabel}
            </span>
            {profile?.academic_background && (
              <span className="inline-block text-[10px] font-semibold px-2.5 py-1 bg-slate-100 text-slate-600 border border-slate-200 rounded-lg select-none">
                {profile.academic_background}
              </span>
            )}
            {profile?.has_vector && (
              <span className="text-[10px] font-bold text-emerald-700 border border-emerald-200 bg-emerald-50 px-2.5 py-1 rounded-lg uppercase tracking-widest">
                ✓ Profile Active
              </span>
            )}
          </div>

          <button
            onClick={() => navigate('/settings')}
            className="mt-3 inline-flex items-center space-x-1.5 border border-[#006a61] text-[#006a61] text-xs font-semibold px-3.5 py-1.5 rounded-lg bg-white hover:bg-teal-50 transition-colors active:scale-95"
          >
            <Edit className="w-3.5 h-3.5" />
            <span>Edit Profile</span>
          </button>
        </div>
      </section>

      {/* Bento grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">

        {/* Left: Research profile card */}
        <div className="lg:col-span-8 space-y-6">

          {/* Research statement */}
          {profile ? (
            <section className="bg-white border border-[#c6c6cd] rounded-xl p-6 shadow-sm space-y-5">
              <h2 className="font-serif font-bold text-base text-[#0b1c30]">Research Profile</h2>

              {profile.current_research_problem && (
                <div className="space-y-1.5">
                  <span className="text-[9px] font-bold uppercase tracking-widest text-slate-400 block">Research Statement</span>
                  <p className="text-sm text-slate-700 leading-relaxed">{profile.current_research_problem}</p>
                </div>
              )}

              {/* Research vectors / interests */}
              {interests.length > 0 && (
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[9px] font-bold uppercase tracking-widest text-slate-400">Research Vectors</span>
                    <button
                      onClick={() => navigate('/settings')}
                      className="text-[#006a61] hover:text-teal-700 transition-colors p-1"
                      title="Edit interests"
                    >
                      <Edit className="w-4 h-4" />
                    </button>
                  </div>
                  <p className="text-[11px] text-slate-400">
                    Current focus areas guiding recommendations and peer matching.
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {interests.map(tag => (
                      <span
                        key={tag}
                        className="bg-slate-100 border border-[#c6c6cd]/50 pl-3 pr-2.5 py-1.5 rounded-full text-xs font-semibold text-slate-700 select-none hover:bg-slate-50 inline-flex items-center gap-1.5"
                      >
                        {tag}
                      </span>
                    ))}
                    <button
                      onClick={() => navigate('/settings')}
                      className="inline-flex items-center justify-center w-8 h-8 rounded-full border border-dashed border-slate-400 text-slate-400 hover:text-[#0b1c30] hover:border-slate-600 transition-colors"
                      title="Add interest"
                    >
                      <Plus className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              )}
            </section>
          ) : (
            <div className="bg-amber-50 border border-amber-100 rounded-xl p-6 space-y-3">
              <p className="text-sm font-semibold text-amber-700">
                Your research profile is incomplete. Complete it to get personalised recommendations.
              </p>
              <button
                onClick={() => navigate('/settings')}
                className="px-5 py-2.5 bg-[#131b2e] text-white font-bold text-xs uppercase tracking-widest rounded-xl hover:bg-slate-800 transition-all"
              >
                Complete Profile →
              </button>
            </div>
          )}
        </div>

        {/* Right: Quick stats panel */}
        <aside className="lg:col-span-4 bg-white border border-[#c6c6cd] rounded-xl p-6 shadow-sm h-fit space-y-5">
          <h2 className="font-serif font-bold text-base text-[#0b1c30]">Account Details</h2>

          <div className="space-y-4">
            <div className="flex items-start gap-3">
              <div className="w-8 h-8 rounded-lg bg-slate-50 border border-slate-100 flex items-center justify-center shrink-0">
                <User className="w-4 h-4 text-slate-400" />
              </div>
              <div>
                <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-0.5">Name</p>
                <p className="text-xs font-semibold text-[#0b1c30]">{user.name}</p>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <div className="w-8 h-8 rounded-lg bg-slate-50 border border-slate-100 flex items-center justify-center shrink-0">
                <Atom className="w-4 h-4 text-slate-400" />
              </div>
              <div>
                <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-0.5">Role</p>
                <p className="text-xs font-semibold text-[#0b1c30]">{roleLabel}</p>
              </div>
            </div>

            {profile?.academic_background && (
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-lg bg-slate-50 border border-slate-100 flex items-center justify-center shrink-0">
                  <MapPin className="w-4 h-4 text-slate-400" />
                </div>
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-0.5">Domain</p>
                  <p className="text-xs font-semibold text-[#0b1c30]">{profile.academic_background}</p>
                </div>
              </div>
            )}
          </div>

          <button
            onClick={() => navigate('/settings')}
            className="mt-4 w-full inline-flex items-center justify-between border border-[#006a61] text-[#006a61] text-xs font-semibold px-4 py-2.5 rounded-lg bg-white hover:bg-teal-50 transition-colors"
          >
            <span>Manage Settings</span>
            <ChevronRight className="w-4 h-4" />
          </button>
        </aside>

      </div>
    </div>
  );
};

export default ProfileView;
