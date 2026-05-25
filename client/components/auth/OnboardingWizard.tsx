import React, { useState } from 'react';
import { apiFetch } from '../../services/api';

type UserRole = 'Student' | 'Researcher' | 'Professor' | 'Engineer' | 'UG_Student';

const ROLES: { value: UserRole; label: string; desc: string }[] = [
  { value: 'UG_Student',  label: 'Undergrad',   desc: 'BSc / BTech / BA student' },
  { value: 'Student',     label: 'Grad Student', desc: 'MSc / MTech / MA student' },
  { value: 'Researcher',  label: 'Researcher',   desc: 'Independent or PhD researcher' },
  { value: 'Professor',   label: 'Faculty',      desc: 'Lecturer, Asst/Assoc/Full Professor' },
  { value: 'Engineer',    label: 'Engineer',     desc: 'Industry or R&D engineer' },
];

const DOMAINS = [
  'Computer Science', 'Electrical Engineering', 'Mechanical Engineering',
  'Physics', 'Mathematics', 'Biology', 'Chemistry', 'Materials Science',
  'Medicine / Health Sciences', 'Economics', 'Social Sciences',
  'Environmental Science', 'Data Science / AI', 'Interdisciplinary',
];

const StepBar: React.FC<{ current: number; total: number; labels: string[] }> = ({ current, total, labels }) => (
  <div className="flex items-center gap-2 mb-8">
    {labels.map((label, i) => (
      <React.Fragment key={label}>
        <div className="flex flex-col items-center">
          <div className={`w-7 h-7 rounded-full flex items-center justify-center text-[10px] font-black transition-colors ${
            i + 1 < current
              ? 'bg-black dark:bg-white text-white dark:text-black'
              : i + 1 === current
                ? 'border-2 border-black dark:border-white text-black dark:text-white'
                : 'border-2 border-slate-200 dark:border-neutral-700 text-slate-400'
          }`}>
            {i + 1 < current ? '✓' : i + 1}
          </div>
          <span className={`text-[9px] font-bold uppercase tracking-widest mt-1 ${
            i + 1 === current ? 'text-black dark:text-white' : 'text-slate-400 dark:text-slate-600'
          }`}>{label}</span>
        </div>
        {i < total - 1 && (
          <div className={`flex-1 h-px mb-4 ${i + 1 < current ? 'bg-black dark:bg-white' : 'bg-slate-200 dark:bg-neutral-700'}`} />
        )}
      </React.Fragment>
    ))}
  </div>
);

interface OnboardingWizardProps {
  onFinish: () => void;
}

const OnboardingWizard: React.FC<OnboardingWizardProps> = ({ onFinish }) => {
  const [step, setStep] = useState(1);

  const [role, setRole] = useState<UserRole>('Researcher');
  const [domain, setDomain] = useState('');
  const [statement, setStatement] = useState('');
  const [interests, setInterests] = useState<string[]>([]);
  const [interestInput, setInterestInput] = useState('');

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const addInterest = () => {
    const t = interestInput.trim();
    if (t && !interests.includes(t)) setInterests(p => [...p, t]);
    setInterestInput('');
  };

  const removeInterest = (t: string) => setInterests(p => p.filter(x => x !== t));

  const handleFinish = async () => {
    if (!domain) { setError('Please select a research domain.'); return; }
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch('/api/v1/profile', {
        method: 'POST',
        body: JSON.stringify({
          role,
          academic_background: domain,
          current_research_problem: statement,
          research_interests: interests.join(', '),
          bio: statement,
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

  const cardClass = 'bg-white dark:bg-neutral-900 border border-slate-100 dark:border-neutral-800 rounded-2xl p-8 shadow-sm';

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-black flex items-center justify-center p-4">
      <div className="w-full max-w-xl">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-10 h-10 bg-black dark:bg-zinc-800 rounded-xl mb-4">
            <span className="text-white font-black text-xl leading-none">R</span>
          </div>
          <h1 className="text-xl font-extrabold tracking-tighter text-black dark:text-white uppercase">Set up your profile</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">We'll personalise your discovery feed based on your research.</p>
        </div>

        <StepBar current={step} total={2} labels={['Role', 'Research']} />

        {step === 1 && (
          <div className={cardClass}>
            <h3 className="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-5">What best describes you?</h3>
            <div className="space-y-2">
              {ROLES.map(r => (
                <button
                  key={r.value}
                  onClick={() => setRole(r.value)}
                  className={`w-full flex items-center gap-4 px-4 py-3.5 rounded-xl border text-left transition-all ${
                    role === r.value
                      ? 'border-black dark:border-white bg-black dark:bg-white text-white dark:text-black shadow-md'
                      : 'border-slate-200 dark:border-neutral-700 hover:border-slate-400 dark:hover:border-neutral-500 bg-white dark:bg-neutral-900'
                  }`}
                >
                  <div className="flex-1">
                    <p className={`text-sm font-black uppercase tracking-widest ${role === r.value ? '' : 'text-black dark:text-white'}`}>{r.label}</p>
                    <p className={`text-[11px] mt-0.5 ${role === r.value ? 'opacity-70' : 'text-slate-500 dark:text-slate-400'}`}>{r.desc}</p>
                  </div>
                  {role === r.value && (
                    <svg className="w-4 h-4 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
                    </svg>
                  )}
                </button>
              ))}
            </div>
            <button
              onClick={() => setStep(2)}
              className="mt-6 w-full py-3 bg-black dark:bg-white text-white dark:text-black font-black text-xs uppercase tracking-widest rounded-xl hover:bg-zinc-800 dark:hover:bg-slate-200 transition-all shadow-md"
            >
              Continue →
            </button>
          </div>
        )}

        {step === 2 && (
          <div className={cardClass}>
            <h3 className="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-5">Research profile</h3>

            {/* Domain */}
            <div className="mb-5">
              <label className="block text-[10px] font-black uppercase tracking-widest text-slate-400 mb-2">Research Domain</label>
              <select
                value={domain}
                onChange={e => setDomain(e.target.value)}
                className="w-full bg-white dark:bg-neutral-900 border border-slate-200 dark:border-neutral-800 rounded-xl px-4 py-3 text-sm text-slate-800 dark:text-white focus:outline-none focus:border-black dark:focus:border-white transition-colors"
              >
                <option value="">Select your primary domain…</option>
                {DOMAINS.map(d => <option key={d} value={d}>{d}</option>)}
              </select>
            </div>

            {/* Statement */}
            <div className="mb-5">
              <label className="block text-[10px] font-black uppercase tracking-widest text-slate-400 mb-2">Research Statement</label>
              <textarea
                value={statement}
                onChange={e => setStatement(e.target.value)}
                rows={4}
                placeholder="Describe your current research focus, problems you're working on, or topics you're interested in…"
                className="w-full bg-white dark:bg-neutral-900 border border-slate-200 dark:border-neutral-800 rounded-xl px-4 py-3 text-sm text-slate-800 dark:text-white focus:outline-none focus:border-black dark:focus:border-white transition-colors placeholder-slate-300 dark:placeholder-neutral-600 resize-none"
              />
            </div>

            {/* Interests */}
            <div className="mb-6">
              <label className="block text-[10px] font-black uppercase tracking-widest text-slate-400 mb-2">Research Interests</label>
              <div className="flex gap-2">
                <input
                  value={interestInput}
                  onChange={e => setInterestInput(e.target.value)}
                  onKeyDown={e => { if (e.key === 'Enter') { e.preventDefault(); addInterest(); } }}
                  placeholder="e.g. machine learning, climate change…"
                  className="flex-1 bg-white dark:bg-neutral-900 border border-slate-200 dark:border-neutral-800 rounded-xl px-4 py-2.5 text-sm text-slate-800 dark:text-white focus:outline-none focus:border-black dark:focus:border-white transition-colors placeholder-slate-300 dark:placeholder-neutral-600"
                />
                <button
                  type="button"
                  onClick={addInterest}
                  className="px-4 py-2.5 bg-slate-100 dark:bg-neutral-800 rounded-xl text-sm font-black text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-neutral-700 transition-colors uppercase tracking-widest"
                >
                  Add
                </button>
              </div>
              {interests.length > 0 && (
                <div className="flex flex-wrap gap-1.5 mt-3">
                  {interests.map(t => (
                    <span
                      key={t}
                      className="flex items-center gap-1.5 text-[11px] bg-violet-50 dark:bg-violet-900/30 border border-violet-200 dark:border-violet-700 text-violet-700 dark:text-violet-300 px-2.5 py-1 rounded-lg font-semibold"
                    >
                      {t}
                      <button onClick={() => removeInterest(t)} className="text-violet-400 hover:text-violet-700 leading-none">×</button>
                    </span>
                  ))}
                </div>
              )}
            </div>

            {error && <p className="text-xs text-red-500 mb-4 font-medium">{error}</p>}

            <div className="flex gap-3">
              <button
                onClick={() => setStep(1)}
                className="px-6 py-3 border border-slate-200 dark:border-neutral-800 text-slate-500 dark:text-slate-400 font-black text-xs uppercase tracking-widest rounded-xl hover:border-black dark:hover:border-white hover:text-black dark:hover:text-white transition-all"
              >
                Back
              </button>
              <button
                onClick={handleFinish}
                disabled={loading || !domain}
                className="flex-1 py-3 bg-black dark:bg-white text-white dark:text-black font-black text-xs uppercase tracking-widest rounded-xl hover:bg-zinc-800 dark:hover:bg-slate-200 transition-all shadow-md disabled:opacity-40"
              >
                {loading ? 'Saving…' : 'Finish Setup →'}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default OnboardingWizard;
