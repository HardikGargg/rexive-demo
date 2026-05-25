import React from 'react';

const Spinner: React.FC<{ size?: 'sm' | 'md' | 'lg' }> = ({ size = 'md' }) => {
  const dim = size === 'sm' ? 'w-4 h-4' : size === 'lg' ? 'w-10 h-10' : 'w-6 h-6';
  return (
    <div className={`${dim} border-2 border-slate-200 dark:border-neutral-700 border-t-violet-500 rounded-full animate-spin`} />
  );
};

export default Spinner;
