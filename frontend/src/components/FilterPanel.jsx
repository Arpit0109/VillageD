import React from 'react';
import { Filter, RotateCcw, Check, ChevronDown } from 'lucide-react';

export const NAGPUR_TALUKAS = [
  'Nagpur Rural',
  'Hingna',
  'Kamptee',
  'Katol',
  'Narkhed',
  'Savner',
  'Kalameshwar',
  'Ramtek',
  'Mauda',
  'Parseoni',
  'Umred',
  'Kuhi',
  'Bhiwapur',
];

export const SECTORS = [
  'Drinking Water',
  'Education',
  'Healthcare',
  'Road Connectivity',
  'Electricity',
  'Sanitation & Waste',
];

export const PRIORITY_TIERS = ['Critical', 'High', 'Medium', 'Low'];

export default function FilterPanel({
  filters = {},
  onChange,
  onReset,
  availableTalukas = NAGPUR_TALUKAS,
  showSector = true,
  showPriority = true,
  showInhabited = true,
  className = '',
}) {
  const activeCount = Object.entries(filters).filter(([key, val]) => {
    if (val === undefined || val === null || val === '' || val === 'All') return false;
    return true;
  }).length;

  return (
    <div className={`bg-white border border-slate-200 rounded-xl p-4 shadow-sm ${className}`}>
      <div className="flex items-center justify-between mb-3 pb-2 border-b border-slate-100">
        <div className="flex items-center gap-2">
          <Filter className="w-4 h-4 text-blue-600" />
          <span className="text-xs font-semibold text-slate-800 tracking-wide uppercase">
            Filter Controls
          </span>
          {activeCount > 0 && (
            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-50 text-blue-700 border border-blue-200">
              {activeCount} active
            </span>
          )}
        </div>

        {activeCount > 0 && (
          <button
            onClick={onReset}
            className="flex items-center gap-1.5 text-xs text-slate-400 hover:text-rose-600 transition-colors"
            title="Reset all filters"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Reset</span>
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3 text-xs">
        {/* Taluka Selector */}
        <div>
          <label className="block text-[11px] font-medium text-slate-600 mb-1">
            Taluka / Sub-district
          </label>
          <div className="relative">
            <select
              value={filters.taluka || 'All'}
              onChange={(e) => onChange('taluka', e.target.value)}
              className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-slate-800 focus:outline-none focus:ring-1 focus:ring-blue-500 appearance-none text-xs"
            >
              <option value="All">All 13 Rural Talukas</option>
              {availableTalukas.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
            <ChevronDown className="w-3.5 h-3.5 text-slate-400 absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
          </div>
        </div>

        {/* Priority Tier */}
        {showPriority && (
          <div>
            <label className="block text-[11px] font-medium text-slate-600 mb-1">
              Priority Tier
            </label>
            <div className="relative">
              <select
                value={filters.priority || 'All'}
                onChange={(e) => onChange('priority', e.target.value)}
                className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-slate-800 focus:outline-none focus:ring-1 focus:ring-blue-500 appearance-none text-xs"
              >
                <option value="All">All Priority Levels</option>
                {PRIORITY_TIERS.map((tier) => (
                  <option key={tier} value={tier}>
                    {tier} Priority
                  </option>
                ))}
              </select>
              <ChevronDown className="w-3.5 h-3.5 text-slate-400 absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            </div>
          </div>
        )}

        {/* Sector */}
        {showSector && (
          <div>
            <label className="block text-[11px] font-medium text-slate-600 mb-1">
              Infrastructure Sector
            </label>
            <div className="relative">
              <select
                value={filters.sector || 'All'}
                onChange={(e) => onChange('sector', e.target.value)}
                className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-slate-800 focus:outline-none focus:ring-1 focus:ring-blue-500 appearance-none text-xs"
              >
                <option value="All">All Sectors</option>
                {SECTORS.map((sec) => (
                  <option key={sec} value={sec}>
                    {sec}
                  </option>
                ))}
              </select>
              <ChevronDown className="w-3.5 h-3.5 text-slate-400 absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            </div>
          </div>
        )}

        {/* Habitation Status */}
        {showInhabited && (
          <div>
            <label className="block text-[11px] font-medium text-slate-600 mb-1">
              Census Habitation Status
            </label>
            <div className="relative">
              <select
                value={filters.inhabited || 'All'}
                onChange={(e) => onChange('inhabited', e.target.value)}
                className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-slate-800 focus:outline-none focus:ring-1 focus:ring-blue-500 appearance-none text-xs"
              >
                <option value="All">All Villages (1,859)</option>
                <option value="inhabited">Inhabited Only (1,617)</option>
                <option value="uninhabited">Uninhabited Only (242)</option>
              </select>
              <ChevronDown className="w-3.5 h-3.5 text-slate-400 absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
