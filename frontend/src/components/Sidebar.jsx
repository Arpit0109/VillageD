import React from 'react';
import {
  LayoutDashboard,
  Building2,
  FileText,
  Users,
  Droplets,
  TrendingUp,
  Brain,
  MapPin,
  Briefcase,
  Sliders,
  Sparkles,
  MessageSquareWarning,
  FileSpreadsheet,
  Settings,
  LogIn,
  X,
  ChevronRight
} from 'lucide-react';

export const NAVIGATION_SECTIONS = [
  {
    title: 'Executive',
    items: [
      { id: 'dashboard', label: 'Main Dashboard', icon: LayoutDashboard, badge: null },
    ],
  },
  {
    title: 'Census & Amenities',
    items: [
      { id: 'villages', label: 'Village Directory', icon: Building2, badge: '1,859' },
      { id: 'village-detail', label: 'Village Details', icon: FileText, badge: null },
      { id: 'population-analytics', label: 'Population Analytics', icon: Users, badge: null },
      { id: 'amenities', label: 'Village Amenities', icon: Droplets, badge: null },
    ],
  },
  {
    title: 'AI & Spatial Analysis',
    items: [
      { id: 'prediction', label: 'AI Priority Analysis', icon: TrendingUp, badge: 'XGBoost' },
      { id: 'explainability', label: 'SHAP Explainability', icon: Brain, badge: 'SHAP' },
      { id: 'gis', label: 'GIS Hotspot Map', icon: MapPin, badge: 'DBSCAN' },
    ],
  },
  {
    title: 'Planning & Governance',
    items: [
      { id: 'projects', label: 'Project Management', icon: Briefcase, badge: null },
      { id: 'optimization', label: 'Budget Optimization', icon: Sliders, badge: 'OR-Tools' },
      { id: 'simulation', label: 'What-If Simulator', icon: Sparkles, badge: null },
      { id: 'complaints', label: 'Complaints Management', icon: MessageSquareWarning, badge: 'DistilBERT' },
    ],
  },
  {
    title: 'System & Reports',
    items: [
      { id: 'reports', label: 'Reports & Export', icon: FileSpreadsheet, badge: null },
      { id: 'settings', label: 'System Settings', icon: Settings, badge: null },
      { id: 'login', label: 'Portal Access / Login', icon: LogIn, badge: null },
    ],
  },
];

export default function Sidebar({ activeTab, setActiveTab, isOpen, onClose }) {
  const handleSelect = (id) => {
    setActiveTab(id);
    if (onClose) onClose();
  };

  return (
    <>
      {/* Mobile Backdrop */}
      {isOpen && (
        <div
          onClick={onClose}
          className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm z-40 lg:hidden transition-opacity"
        />
      )}

      {/* Sidebar Drawer */}
      <aside
        className={`fixed lg:static top-0 bottom-0 left-0 z-50 w-72 bg-white border-r border-slate-200 flex flex-col justify-between transition-transform duration-300 ease-in-out shrink-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        {/* Header (Mobile Close Button) */}
        <div className="flex items-center justify-between p-4 border-b border-slate-200 lg:hidden">
          <div className="flex items-center gap-2">
            <span className="font-bold text-slate-800 text-sm">Navigation Menu</span>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg bg-slate-100 text-slate-500 hover:text-slate-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Scrollable Navigation Items */}
        <div className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
          {NAVIGATION_SECTIONS.map((section) => (
            <div key={section.title}>
              <p className="px-3 text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1.5">
                {section.title}
              </p>
              <div className="space-y-0.5">
                {section.items.map((item) => {
                  const Icon = item.icon;
                  const isActive = activeTab === item.id;
                  return (
                    <button
                      key={item.id}
                      onClick={() => handleSelect(item.id)}
                      className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition-all group ${
                        isActive
                          ? 'bg-blue-600 text-white shadow-sm font-semibold'
                          : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                      }`}
                    >
                      <div className="flex items-center gap-2.5 truncate">
                        <Icon
                          className={`w-4 h-4 shrink-0 ${
                            isActive ? 'text-white' : 'text-slate-500 group-hover:text-slate-700'
                          }`}
                        />
                        <span className="truncate">{item.label}</span>
                      </div>
                      <div className="flex items-center gap-1.5 shrink-0">
                        {item.badge && (
                          <span
                            className={`text-[9px] px-1.5 py-0.5 rounded font-mono font-bold uppercase tracking-tight ${
                              isActive
                                ? 'bg-blue-500/40 text-blue-100 border border-blue-400/30'
                                : 'bg-slate-100 text-slate-600 border border-slate-200'
                            }`}
                          >
                            {item.badge}
                          </span>
                        )}
                        {isActive && <ChevronRight className="w-3.5 h-3.5 text-blue-200" />}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>

        {/* District Administrative Footer */}
        <div className="p-4 border-t border-slate-200 bg-slate-50">
          <div className="text-[11px] text-slate-600 space-y-1">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-slate-800">Nagpur District</span>
              <span className="text-[10px] font-mono font-bold text-emerald-700 bg-emerald-50 px-1.5 py-0.5 rounded border border-emerald-200">
                13 TALUKAS
              </span>
            </div>
            <p className="text-[10px] text-slate-500">Rural Village Development System</p>
            <div className="pt-2 flex items-center gap-1.5 text-[10px] text-emerald-700 font-medium">
              <span className="w-2 h-2 rounded-full bg-emerald-600 animate-pulse"></span>
              <span>Census 2011 Data Verified</span>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}
