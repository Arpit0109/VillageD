import React from 'react';

export default function PriorityBadge({ category, score, showScore = true }) {
  let colorClasses = 'bg-slate-100 text-slate-600 border-slate-200';

  switch (category) {
    case 'Critical':
      colorClasses = 'bg-rose-50 text-rose-700 border-rose-200';
      break;
    case 'High':
      colorClasses = 'bg-amber-50 text-amber-700 border-amber-200';
      break;
    case 'Medium':
      colorClasses = 'bg-blue-50 text-blue-700 border-blue-200';
      break;
    case 'Low':
      colorClasses = 'bg-emerald-50 text-emerald-700 border-emerald-200';
      break;
    case 'Not Applicable':
    case 'N/A':
      colorClasses = 'bg-slate-100 text-slate-500 border-slate-200';
      break;
    default:
      break;
  }

  const isNA = category === 'Not Applicable' || category === 'N/A';

  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${colorClasses}`}>
      <span className="w-1.5 h-1.5 rounded-full bg-current"></span>
      {isNA ? 'Not Applicable' : category}
      {showScore && score !== undefined && !isNA && (
        <span className="opacity-80 font-mono">({score})</span>
      )}
    </span>
  );
}
