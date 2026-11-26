import React from 'react';
import { Landmark, ShieldCheck, Activity, Menu, User, Bell, Database, LogOut } from 'lucide-react';

export default function Navbar({ onToggleSidebar, activeTab, currentUser, onLogout }) {
  const isOfficer = currentUser?.role === 'Officer';
  const roleBadge = currentUser ? (isOfficer ? 'Government Officer' : 'Administrator') : 'Guest';

  return (
    <header className="h-16 bg-white/95 backdrop-blur-md border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between sticky top-0 z-40 shadow-sm">
      <div className="flex items-center gap-3">
        {/* Mobile Hamburger Toggle */}
        <button
          onClick={onToggleSidebar}
          className="lg:hidden p-2 rounded-lg bg-slate-100 border border-slate-200 text-slate-600 hover:text-slate-900 hover:bg-slate-200 transition"
          aria-label="Toggle navigation menu"
        >
          <Menu className="w-5 h-5" />
        </button>

        {/* Government Emblem / Logo */}
        <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-blue-700 via-indigo-600 to-emerald-500 flex items-center justify-center shadow-lg shadow-blue-500/20 shrink-0">
          <Landmark className="w-5 h-5 text-white" />
        </div>

        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-sm sm:text-base font-bold text-slate-900 tracking-wide truncate">
              Nagpur Rural AI Village Simulator
            </h1>
            <span className="hidden sm:inline-block px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
              OFFICIAL GOVT PORTAL
            </span>
          </div>
          <p className="text-[11px] text-slate-500 hidden sm:block">
            Government of Maharashtra • Zilla Parishad & Collectorate Planning Division
          </p>
        </div>
      </div>

      <div className="flex items-center gap-3 sm:gap-4">
        {/* District Census Scope Pill */}
        <div className="hidden xl:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-100 border border-slate-200 text-xs text-slate-700">
          <Database className="w-3.5 h-3.5 text-blue-600" />
          <span>Scope: <strong className="text-slate-900">13 Rural Talukas</strong> (1,859 Villages)</span>
        </div>

        {/* Live Backend Health Pill */}
        <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-100 border border-slate-200 text-xs text-slate-700">
          <span className="flex h-2 w-2 relative">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
          </span>
          <span className="text-[11px] font-medium">Census DB & Solvers Online</span>
        </div>

        {/* User Profile Badge */}
        <div className="flex items-center gap-2.5 pl-2 border-l border-slate-200">
          <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-blue-600 to-indigo-700 flex items-center justify-center text-white text-xs font-semibold shadow-inner border border-blue-400/30">
            {currentUser?.name?.split(' ').map((n) => n[0]).join('').slice(0, 2) || (currentUser?.username?.slice(0, 2).toUpperCase()) || 'GU'}
          </div>
          <div className="hidden sm:block text-left">
            <div className="text-xs font-semibold text-slate-800 leading-tight">
              {currentUser?.name || currentUser?.full_name || currentUser?.username || 'Unauthenticated'}
            </div>
            <div className="flex items-center gap-1.5 mt-0.5">
              <span className={`text-[10px] font-semibold px-1.5 py-0.5 rounded font-mono ${
                !currentUser ? 'bg-slate-50 text-slate-600 border border-slate-200' : isOfficer ? 'bg-blue-50 text-blue-700 border border-blue-200' : 'bg-amber-50 text-amber-700 border border-amber-200'
              }`}>
                {roleBadge}
              </span>
            </div>
          </div>

          {/* Logout Button */}
          {currentUser && onLogout && (
            <button
              onClick={onLogout}
              title="Logout session"
              className="ml-2 p-1.5 rounded-lg bg-slate-100 hover:bg-rose-50 text-slate-500 hover:text-rose-600 border border-slate-200 hover:border-rose-200 transition"
            >
              <LogOut className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
