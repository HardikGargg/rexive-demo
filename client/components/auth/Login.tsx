import React, { useState } from 'react';
import { signInWithGoogle } from '../../firebase';

interface LoginProps {
  onSuccess: () => void;
  serverError?: string | null;
}

const Login: React.FC<LoginProps> = ({ onSuccess, serverError }) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleGoogleSignIn = async () => {
    setLoading(true);
    setError(null);
    try {
      await signInWithGoogle();
      onSuccess();
    } catch (err: any) {
      setError(err.message ?? 'Sign-in failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-white dark:bg-black flex items-center justify-center p-4">
      <div className="w-full max-w-sm">
        {/* Logo */}
        <div className="text-center mb-10">
          <div className="inline-flex items-center justify-center w-14 h-14 bg-black dark:bg-zinc-800 rounded-2xl mb-5 shadow-lg">
            <span className="text-white font-black text-3xl leading-none">R</span>
          </div>
          <h1 className="text-3xl font-extrabold tracking-tighter text-black dark:text-white uppercase">Rexive</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-2 font-medium">
            Research discovery for venues, fellowships & grants
          </p>
        </div>

        <div className="bg-white dark:bg-neutral-900 border border-slate-100 dark:border-neutral-800 rounded-2xl p-8 shadow-sm">
          <h2 className="text-[11px] font-black uppercase tracking-widest text-slate-400 dark:text-slate-500 mb-6 text-center">
            Sign in to continue
          </h2>

          <button
            onClick={handleGoogleSignIn}
            disabled={loading}
            className="w-full flex items-center justify-center gap-3 py-3.5 px-6 rounded-xl bg-white dark:bg-neutral-800 border border-slate-200 dark:border-neutral-700 hover:border-slate-300 dark:hover:border-neutral-600 hover:shadow-sm transition-all disabled:opacity-60 group"
          >
            {loading ? (
              <div className="w-5 h-5 border-2 border-slate-300 border-t-slate-700 rounded-full animate-spin" />
            ) : (
              <svg className="w-5 h-5" viewBox="0 0 24 24">
                <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
                <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
              </svg>
            )}
            <span className="text-sm font-black uppercase tracking-widest text-slate-700 dark:text-slate-200 group-hover:text-black dark:group-hover:text-white">
              {loading ? 'Signing in…' : 'Continue with Google'}
            </span>
          </button>

          {(error || serverError) && (
            <p className="mt-4 text-xs text-red-500 text-center font-medium">
              {error || serverError}
            </p>
          )}

          <p className="text-[10px] text-slate-400 dark:text-slate-600 text-center mt-6 leading-relaxed">
            By signing in, you agree to our Terms of Service and Privacy Policy.
          </p>
        </div>
      </div>
    </div>
  );
};

export default Login;
