import React, { useState, useEffect } from 'react';
import { apiFetch } from '../../services/api';
import { getTaxonomyTree } from '../../services/taxonomyService';
import type { TaxonomyDomain } from '../../types';
import {
  GraduationCap,
  FlaskConical,
  UserSquare,
  Building,
  ChevronRight,
  ArrowLeft,
  Check,
  Sparkles,
  X,
  Atom,
  Search,
  Tags,
} from 'lucide-react';

type UserRole = 'Student' | 'Researcher' | 'Professor' | 'Engineer' | 'UG_Student';

const ROLES: { value: UserRole; label: string; desc: string; icon: React.ElementType }[] = [
  { value: 'UG_Student',  label: 'Undergrad',    desc: 'BSc / BTech / BA student',            icon: GraduationCap },
  { value: 'Student',     label: 'Grad Student',  desc: 'MSc / MTech / MA student',            icon: FlaskConical  },
  { value: 'Researcher',  label: 'Researcher',    desc: 'Independent or PhD researcher',       icon: UserSquare    },
  { value: 'Professor',   label: 'Faculty',       desc: 'Lecturer, Asst/Assoc/Full Professor', icon: Building      },
  { value: 'Engineer',    label: 'Engineer',      desc: 'Industry or R&D engineer',            icon: Building      },
];

const DOMAINS = [
  'Computer Science', 'Electrical Engineering', 'Mechanical Engineering',
  'Physics', 'Mathematics', 'Biology', 'Chemistry', 'Materials Science',
  'Medicine / Health Sciences', 'Economics', 'Social Sciences',
  'Environmental Science', 'Data Science / AI', 'Interdisciplinary',
];

const STEPS = [
  { num: 1, title: 'Role',      subtitle: 'Standing'       },
  { num: 2, title: 'Research',  subtitle: 'Focus areas'    },
  { num: 3, title: 'Interests', subtitle: 'Taxonomy labels' },
];

interface OnboardingWizardProps {
  onFinish: () => void;
}

const OnboardingWizard: React.FC<OnboardingWizardProps> = ({ onFinish }) => {
  const [step, setStep] = useState(1);

  // Step 1
  const [role, setRole] = useState<UserRole>('Researcher');

  // Step 2
  const [domain,        setDomain]        = useState('');
  const [statement,     setStatement]     = useState('');
  const [interests,     setInterests]     = useState<string[]>([]);
  const [interestInput, setInterestInput] = useState('');

  // Step 3 — taxonomy
  const [taxonomyTree,    setTaxonomyTree]    = useState<TaxonomyDomain[]>([]);
  const [taxonomyLoading, setTaxonomyLoading] = useState(false);
  const [taxonomyError,   setTaxonomyError]   = useState<string | null>(null);
  const [selectedSlugs,   setSelectedSlugs]   = useState<string[]>([]);
  const [labelSearch,     setLabelSearch]     = useState('');

  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState<string | null>(null);

  // Load taxonomy tree when reaching step 3
  useEffect(() => {
    if (step === 3 && taxonomyTree.length === 0 && !taxonomyLoading) {
      setTaxonomyLoading(true);
      setTaxonomyError(null);
      getTaxonomyTree()
        .then(setTaxonomyTree)
        .catch(() => setTaxonomyError('Could not load taxonomy labels. You can skip this step.'))
        .finally(() => setTaxonomyLoading(false));
    }
  }, [step]);

  const addInterest = (e?: React.FormEvent) => {
    e?.preventDefault();
    const t = interestInput.trim();
    if (t && !interests.includes(t)) setInterests(p => [...p, t]);
    setInterestInput('');
  };

  const removeInterest = (t: string) => setInterests(p => p.filter(x => x !== t));

  const toggleSlug = (slug: string) => {
    setSelectedSlugs(prev =>
      prev.includes(slug) ? prev.filter(s => s !== slug) : [...prev, slug]
    );
  };

  const getLabelDisplay = (slug: string) => {
    for (const domain of taxonomyTree) {
      const found = domain.labels?.find(l => l.slug === slug);
      if (found) return `${domain.slug.toUpperCase()}: ${found.label}`;
    }
    return slug;
  };

  const handleNext = () => {
    if (step === 2 && !domain) {
      setError('Please select a research domain.');
      return;
    }
    setError(null);
    setStep(s => s + 1);
  };

  const handleFinish = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch('/api/v1/profile', {
        method: 'POST',
        body: JSON.stringify({
          role,
          academic_background:      domain,
          current_research_problem: statement,
          research_interests:       interests.join(', '),
          bio:                      statement,
          interest_labels:          selectedSlugs.length > 0 ? selectedSlugs : undefined,
        }),
      });
      if (!res.ok) {
        const d = await res.json();
        throw new Error(d.detail ?? 'Profile save failed');
      }
      onFinish();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-screen overflow-hidden bg-page">

      {/* Left stepper panel */}
      <aside className="w-72 bg-[#131b2e] shrink-0 p-8 text-[#7c839b] hidden md:flex flex-col justify-between select-none">
        <div className="space-y-12">
          {/* Branding */}
          <div className="flex items-center space-x-3">
            <div className="w-9 h-9 bg-white rounded-full flex items-center justify-center shrink-0 shadow-sm">
              <Atom className="w-5 h-5 text-[#131b2e] stroke-[2.5]" />
            </div>
            <div>
              <span className="text-white text-base font-serif font-extrabold tracking-wide">Onboarding</span>
              <p className="text-[10px] text-slate-400 font-semibold tracking-wider">Configure your profile</p>
            </div>
          </div>

          {/* Vertical steps */}
          <div className="relative space-y-10 pl-6 border-l border-slate-800">
            {STEPS.map(s => {
              const isActive    = step === s.num;
              const isCompleted = step > s.num;
              return (
                <div key={s.num} className="relative z-10">
                  <div className={`absolute -left-[32px] top-0.5 w-5 h-5 rounded-full flex items-center justify-center border text-[9.5px] font-bold ring-4 ring-[#131b2e] transition-all ${
                    isCompleted
                      ? 'bg-emerald-500 border-emerald-500 text-white'
                      : isActive
                        ? 'bg-[#d3e4fe] border-[#d3e4fe] text-[#0b1c30]'
                        : 'bg-[#131b2e] border-slate-700 text-slate-400'
                  }`}>
                    {isCompleted ? <Check className="w-3 h-3 stroke-[3]" /> : s.num}
                  </div>
                  <div className="space-y-0.5">
                    <span className={`text-[11.5px] font-bold block leading-none ${isActive ? 'text-white' : 'text-slate-400'}`}>
                      {s.title}
                    </span>
                    <span className="text-[9.5px] text-slate-500 font-medium">{s.subtitle}</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="space-y-1.5 pt-6 border-t border-slate-800">
          <span className="text-[10px] text-slate-500 block">Setting up account for:</span>
          <span className="text-xs font-semibold text-white">{role}</span>
        </div>
      </aside>

      {/* Main canvas */}
      <main className="flex-1 overflow-y-auto bg-page px-6 py-12 md:p-16 flex items-center justify-center">
        <div className="max-w-2xl w-full bg-white border border-[#c6c6cd] rounded-2xl p-8 shadow-sm space-y-8">

          {/* Step header */}
          <header className="space-y-2 pb-5 border-b border-slate-100">
            <h2 className="text-xl font-serif font-bold text-[#0b1c30] flex items-center gap-2">
              {step === 3
                ? <Tags className="w-5 h-5 text-teal-600" />
                : <Sparkles className="w-5 h-5 text-teal-600" />
              }
              <span>
                {step === 1
                  ? 'Welcome to Rexive'
                  : step === 2
                    ? 'Your Research Profile'
                    : 'Select Research Interests'}
              </span>
            </h2>
            <p className="text-xs text-slate-500 leading-relaxed font-medium">
              {step === 1
                ? "Let's start by understanding your current academic standing."
                : step === 2
                  ? 'Detail your research focus so we can personalise your discovery feed.'
                  : 'Pick taxonomy labels to enable hybrid recommendations — combines semantic similarity with your field expertise.'}
            </p>
          </header>

          {/* ── Step 1 — Role ── */}
          {step === 1 && (
            <div className="space-y-4">
              <span className="text-xs font-bold text-[#0b1c30] block">Primary Academic Role</span>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {ROLES.map(r => {
                  const Icon       = r.icon;
                  const isSelected = role === r.value;
                  return (
                    <button
                      key={r.value}
                      type="button"
                      onClick={() => setRole(r.value)}
                      className={`p-4 border rounded-xl flex items-center space-x-3 transition-all text-left ${
                        isSelected
                          ? 'bg-[#d3e4fe]/45 border-[#006a61] text-[#006a61] ring-1 ring-[#006a61] shadow-sm'
                          : 'border-[#c6c6cd] text-slate-700 hover:border-slate-400 bg-white'
                      }`}
                    >
                      <div className={`w-9 h-9 rounded-lg flex items-center justify-center shrink-0 ${isSelected ? 'bg-teal-50' : 'bg-slate-50'}`}>
                        <Icon className="w-5 h-5" />
                      </div>
                      <div>
                        <p className="text-xs font-semibold leading-snug">{r.label}</p>
                        <p className="text-[10px] text-slate-400 mt-0.5">{r.desc}</p>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* ── Step 2 — Research ── */}
          {step === 2 && (
            <div className="space-y-5">
              <div className="space-y-2">
                <label className="text-xs font-bold text-[#0b1c30] block">Research Domain</label>
                <select
                  value={domain}
                  onChange={e => setDomain(e.target.value)}
                  className="w-full border border-[#c6c6cd] rounded-xl px-4 py-2.5 text-xs text-[#0b1c30] bg-white focus:outline-none focus:border-[#006a61] focus:ring-1 focus:ring-[#006a61]"
                >
                  <option value="">Select your primary domain…</option>
                  {DOMAINS.map(d => <option key={d} value={d}>{d}</option>)}
                </select>
              </div>

              <div className="space-y-2">
                <label className="text-xs font-bold text-[#0b1c30] block">Research Statement</label>
                <textarea
                  value={statement}
                  onChange={e => setStatement(e.target.value)}
                  rows={4}
                  placeholder="Describe your current research focus, problems you're working on, or topics you're interested in…"
                  className="w-full border border-[#c6c6cd] rounded-xl px-4 py-2.5 text-xs text-[#0b1c30] bg-white focus:outline-none focus:border-[#006a61] focus:ring-1 focus:ring-[#006a61] resize-none placeholder-slate-400"
                />
              </div>

              <div className="space-y-2">
                <label className="text-xs font-bold text-[#0b1c30] block">Research Interests</label>
                <form onSubmit={addInterest} className="flex gap-2">
                  <input
                    value={interestInput}
                    onChange={e => setInterestInput(e.target.value)}
                    placeholder="e.g. Semantics, NLP, Astronomy"
                    className="flex-1 border border-[#c6c6cd] rounded-lg px-4 py-2 text-xs font-semibold focus:outline-none focus:border-[#006a61] bg-white"
                  />
                  <button
                    type="submit"
                    className="bg-[#006a61] text-white rounded-lg px-4 py-2 text-xs font-semibold hover:bg-[#006a61]/95 transition-all shadow"
                  >
                    Add
                  </button>
                </form>
                {interests.length > 0 && (
                  <div className="bg-slate-50 border border-slate-100 rounded-xl p-4 flex flex-wrap gap-2">
                    {interests.map(t => (
                      <span
                        key={t}
                        className="bg-white border border-slate-200 pl-3 pr-2 py-1 rounded-full text-xs font-semibold text-[#006a61] flex items-center gap-1 shadow-sm"
                      >
                        {t}
                        <button
                          type="button"
                          onClick={() => removeInterest(t)}
                          className="w-4 h-4 rounded-full flex items-center justify-center hover:bg-rose-50 text-slate-400 hover:text-rose-500"
                        >
                          <X className="w-3 h-3" />
                        </button>
                      </span>
                    ))}
                  </div>
                )}
              </div>

              {error && (
                <p className="text-xs text-red-500 bg-red-50 border border-red-100 rounded-lg px-3 py-2">
                  {error}
                </p>
              )}
            </div>
          )}

          {/* ── Step 3 — Taxonomy Labels ── */}
          {step === 3 && (
            <div className="space-y-5">
              {/* Selected slugs summary */}
              {selectedSlugs.length > 0 && (
                <div className="bg-[#f8fafc] border border-slate-200 rounded-xl p-3 flex flex-wrap gap-2">
                  {selectedSlugs.map(slug => (
                    <span
                      key={slug}
                      className="bg-white border border-[#006a61]/30 pl-2.5 pr-1.5 py-1 rounded-md text-[11px] font-semibold text-[#006a61] flex items-center gap-1 shadow-sm"
                    >
                      {getLabelDisplay(slug)}
                      <button
                        type="button"
                        onClick={() => toggleSlug(slug)}
                        className="w-4 h-4 rounded hover:bg-[#006a61]/10 flex items-center justify-center"
                      >
                        <X className="w-3 h-3" />
                      </button>
                    </span>
                  ))}
                </div>
              )}

              {/* Taxonomy picker */}
              {taxonomyLoading ? (
                <div className="text-center py-10 text-slate-400 text-xs">Loading taxonomy…</div>
              ) : taxonomyError ? (
                <p className="text-xs text-amber-600 bg-amber-50 border border-amber-100 rounded-lg px-3 py-2">
                  {taxonomyError}
                </p>
              ) : (
                <div className="border border-slate-200 rounded-xl overflow-hidden bg-white shadow-sm h-[320px] flex flex-col">
                  {/* Search bar */}
                  <div className="p-3 border-b border-slate-100 bg-slate-50/50">
                    <div className="relative">
                      <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                      <input
                        type="text"
                        value={labelSearch}
                        onChange={e => setLabelSearch(e.target.value)}
                        placeholder="Search labels (e.g. Machine Learning, Neuroscience)…"
                        className="w-full pl-9 pr-4 py-2 bg-white border border-slate-200 rounded-lg text-xs focus:outline-none focus:border-[#006a61] focus:ring-1 focus:ring-[#006a61]"
                      />
                    </div>
                  </div>

                  {/* Label grid */}
                  <div className="flex-1 overflow-y-auto p-4 space-y-6">
                    {taxonomyTree.map(domain => {
                      const q = labelSearch.toLowerCase();
                      const filtered = (domain.labels ?? []).filter(l =>
                        !q ||
                        l.label.toLowerCase().includes(q) ||
                        l.slug.toLowerCase().includes(q) ||
                        l.short_code.toLowerCase().includes(q)
                      );
                      if (filtered.length === 0) return null;
                      return (
                        <div key={domain.id} className="space-y-3">
                          <div className="flex items-center gap-2 text-[#0b1c30] font-semibold text-xs pb-1 border-b border-slate-100">
                            {domain.icon && <span>{domain.icon}</span>}
                            <span>{domain.label}</span>
                          </div>
                          <div className="flex flex-wrap gap-2">
                            {filtered.map(label => {
                              const isSelected = selectedSlugs.includes(label.slug);
                              return (
                                <button
                                  key={label.id}
                                  type="button"
                                  onClick={() => toggleSlug(label.slug)}
                                  className={`px-2.5 py-1.5 rounded-md text-[11px] font-medium transition-all border ${
                                    isSelected
                                      ? 'bg-[#006a61] border-[#006a61] text-white shadow-sm'
                                      : 'bg-white border-slate-200 text-slate-600 hover:border-[#006a61]/50 hover:bg-slate-50'
                                  }`}
                                >
                                  <span className={`mr-1.5 ${isSelected ? 'text-teal-100' : 'text-slate-400'}`}>
                                    {label.short_code}
                                  </span>
                                  {label.label}
                                </button>
                              );
                            })}
                          </div>
                        </div>
                      );
                    })}
                    {taxonomyTree.length > 0 && taxonomyTree.every(d =>
                      !(d.labels ?? []).some(l =>
                        !labelSearch ||
                        l.label.toLowerCase().includes(labelSearch.toLowerCase()) ||
                        l.slug.toLowerCase().includes(labelSearch.toLowerCase())
                      )
                    ) && (
                      <div className="text-center py-8 text-slate-400 text-xs italic">
                        No taxonomy labels found matching "{labelSearch}"
                      </div>
                    )}
                  </div>
                </div>
              )}

              <p className="text-[10px] text-slate-400">
                {selectedSlugs.length > 0
                  ? `${selectedSlugs.length} label${selectedSlugs.length !== 1 ? 's' : ''} selected — boosts relevance of matching venues & fellowships.`
                  : 'Optional — you can skip this and update it later from Settings.'}
              </p>

              {error && (
                <p className="text-xs text-red-500 bg-red-50 border border-red-100 rounded-lg px-3 py-2">
                  {error}
                </p>
              )}
            </div>
          )}

          {/* Footer */}
          <footer className="pt-4 border-t border-slate-100 flex items-center justify-between">
            {step > 1 ? (
              <button
                type="button"
                onClick={() => { setError(null); setStep(s => s - 1); }}
                className="inline-flex items-center space-x-1.5 border border-[#c6c6cd] text-slate-600 bg-white rounded-lg px-4 py-2 text-xs font-semibold hover:bg-slate-50 transition-colors active:scale-95"
              >
                <ArrowLeft className="w-4 h-4" />
                <span>Back</span>
              </button>
            ) : (
              <div />
            )}

            <button
              type="button"
              onClick={step === STEPS.length ? handleFinish : handleNext}
              disabled={loading}
              className="inline-flex items-center space-x-1.5 bg-[#131b2e] text-white rounded-lg px-5 py-2.5 text-xs font-semibold hover:bg-slate-800 transition-colors active:scale-95 ml-auto shadow-sm disabled:opacity-60"
            >
              <span>
                {step === STEPS.length
                  ? (loading ? 'Saving…' : 'Complete Setup')
                  : 'Next Step'}
              </span>
              <ChevronRight className="w-4 h-4" />
            </button>
          </footer>

        </div>
      </main>
    </div>
  );
};

export default OnboardingWizard;
