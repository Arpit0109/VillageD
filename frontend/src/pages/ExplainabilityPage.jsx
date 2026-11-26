import React, { useState, useEffect } from 'react';
import {
  Brain,
  HelpCircle,
  TrendingUp,
  TrendingDown,
  CheckCircle2,
  AlertTriangle,
  Layers,
  ArrowRight,
  Filter,
  Search,
  Sparkles,
  BarChart3,
  Info,
  ChevronRight,
  ShieldAlert,
  ShieldCheck,
  Droplets,
  Zap,
  GraduationCap,
  HeartPulse,
  Trash2,
  Route
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
  ReferenceLine
} from 'recharts';
import { getVillages, getVillageExplanation, getGlobalExplanations } from '../services/api';

const SECTOR_ICONS = {
  Water: Droplets,
  Roads: Route,
  Education: GraduationCap,
  Healthcare: HeartPulse,
  Sanitation: Trash2,
  Electricity: Zap,
  Demographics: Layers,
  General: Brain,
};

const SECTOR_COLORS = {
  Water: 'text-blue-700 bg-blue-50 border-blue-200',
  Roads: 'text-emerald-700 bg-emerald-50 border-emerald-200',
  Education: 'text-cyan-700 bg-cyan-50 border-cyan-200',
  Healthcare: 'text-rose-700 bg-rose-50 border-rose-200',
  Sanitation: 'text-purple-700 bg-purple-50 border-purple-200',
  Electricity: 'text-amber-700 bg-amber-50 border-amber-200',
  Demographics: 'text-slate-700 bg-slate-100 border-slate-200',
};

export default function ExplainabilityPage({ selectedVillage, setSelectedVillage }) {
  const [villages, setVillages] = useState([]);
  const [currentVillageId, setCurrentVillageId] = useState(selectedVillage?.id || 1);
  const [shapData, setShapData] = useState(null);
  const [globalShap, setGlobalShap] = useState(null);
  const [loading, setLoading] = useState(true);
  const [searchVillage, setSearchVillage] = useState('');
  const [selectedSectorFilter, setSelectedSectorFilter] = useState('All');
  const [viewMode, setViewMode] = useState('waterfall'); // 'waterfall' | 'table' | 'global'

  useEffect(() => {
    fetchVillagesList();
    fetchGlobalShapData();
  }, []);

  useEffect(() => {
    if (currentVillageId) {
      fetchVillageShapData(currentVillageId);
    }
  }, [currentVillageId]);

  const fetchVillagesList = async () => {
    try {
      const res = await getVillages({ limit: 300 });
      setVillages(res.data);
      if (!selectedVillage && res.data.length > 0) {
        setCurrentVillageId(res.data[0].id);
      }
    } catch (err) {
      console.error('Error fetching villages list:', err);
    }
  };

  const fetchVillageShapData = async (vId) => {
    setLoading(true);
    try {
      const res = await getVillageExplanation(vId);
      setShapData(res.data);
    } catch (err) {
      console.error('Failed to fetch SHAP explanation:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchGlobalShapData = async () => {
    try {
      const res = await getGlobalExplanations();
      setGlobalShap(res.data);
    } catch (err) {
      console.error('Failed to fetch global SHAP insights:', err);
    }
  };

  const filteredVillages = villages.filter(
    (v) =>
      v.village_name.toLowerCase().includes(searchVillage.toLowerCase()) ||
      (v.taluka_name && v.taluka_name.toLowerCase().includes(searchVillage.toLowerCase()))
  );

  const allContributions = shapData
    ? [...shapData.positive_contributions, ...shapData.negative_contributions].filter(
        (c) => selectedSectorFilter === 'All' || c.sector.toLowerCase() === selectedSectorFilter.toLowerCase()
      )
    : [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-2.5">
            <Brain className="w-7 h-7 text-blue-600" />
            SHAP Explainable AI Studio (TreeExplainer)
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Exact Shapley Feature Attributions & Waterfall Diagnostics for Rural Nagpur Villages • Mathematical Additivity Guaranteed
          </p>
        </div>

        {/* Village Selection Search & Dropdown */}
        <div className="flex items-center gap-2 flex-wrap">
          <div className="relative">
            <Search className="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              placeholder="Search Nagpur village..."
              value={searchVillage}
              onChange={(e) => setSearchVillage(e.target.value)}
              className="pl-8 pr-3 py-1.5 bg-white border border-slate-200 rounded-lg text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:border-blue-500 shadow-sm w-44"
            />
          </div>

          <select
            value={currentVillageId}
            onChange={(e) => {
              const vId = parseInt(e.target.value);
              setCurrentVillageId(vId);
              const found = villages.find((v) => v.id === vId);
              if (found && setSelectedVillage) setSelectedVillage(found);
            }}
            className="bg-white border border-slate-200 rounded-lg text-xs text-slate-800 px-3 py-1.5 focus:outline-none focus:border-blue-500 shadow-sm max-w-[240px]"
          >
            {filteredVillages.slice(0, 80).map((v) => (
              <option key={v.id} value={v.id}>
                {v.village_name} ({v.taluka_name || v.sub_district})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Village Score & Mathematical Additivity Strip */}
      {shapData && (
        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm flex flex-col lg:flex-row items-center justify-between gap-6">
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-2xl bg-blue-50 border border-blue-200 text-blue-600 flex items-center justify-center font-bold text-xl shadow-sm">
              <Brain className="w-7 h-7" />
            </div>
            <div>
              <div className="flex items-center gap-2.5">
                <h3 className="text-xl font-bold text-slate-900 tracking-tight">{shapData.village_name}</h3>
                <span className="text-xs text-blue-700 font-mono px-2 py-0.5 rounded bg-blue-50 border border-blue-200 font-semibold">
                  {shapData.taluka_name} Taluka
                </span>
                <span className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full border ${
                  shapData.priority_category === 'Critical' ? 'bg-rose-50 text-rose-700 border-rose-200' :
                  shapData.priority_category === 'High' ? 'bg-amber-50 text-amber-700 border-amber-200' :
                  'bg-emerald-50 text-emerald-700 border-emerald-200'
                }`}>
                  {shapData.priority_category} Priority
                </span>
              </div>
              <p className="text-xs text-slate-500 mt-1">
                Census 2011 Rural Baseline • Supervised XGBoost Priority Regressor (0–100)
              </p>
            </div>
          </div>

          {/* Mathematical Equation Chain */}
          <div className="flex items-center gap-3 md:gap-5 bg-slate-50 p-3.5 rounded-xl border border-slate-200 font-mono">
            <div className="text-center md:text-right">
              <p className="text-[10px] text-slate-500 uppercase tracking-wider font-sans">Baseline E[f(X)]</p>
              <p className="text-base font-bold text-slate-800">{shapData.base_value.toFixed(2)}</p>
            </div>
            <div className="text-lg text-slate-400 font-bold">+</div>
            <div className="text-center md:text-right">
              <p className="text-[10px] text-slate-500 uppercase tracking-wider font-sans">&sum; &phi; SHAP Deficits</p>
              <p className={`text-base font-bold ${shapData.final_model_output >= shapData.base_value ? 'text-rose-600' : 'text-emerald-600'}`}>
                {(shapData.final_model_output - shapData.base_value) >= 0 ? '+' : ''}
                {(shapData.final_model_output - shapData.base_value).toFixed(2)}
              </p>
            </div>
            <div className="text-lg text-slate-400 font-bold">=</div>
            <div className="text-center md:text-right pl-1 border-l border-slate-200">
              <p className="text-[10px] text-blue-700 uppercase tracking-wider font-sans font-semibold">Final Output f(x)</p>
              <p className="text-2xl font-black text-slate-900">{shapData.final_model_output.toFixed(2)}</p>
            </div>
          </div>
        </div>
      )}

      {/* Dynamic Executive Explanation Summary Card */}
      {shapData && (
        <div className="bg-gradient-to-r from-blue-50/60 via-slate-50 to-emerald-50/40 border border-blue-200 rounded-2xl p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between border-b border-slate-200/60 pb-2.5">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-blue-600" />
              <h3 className="text-sm font-semibold text-slate-900">Algorithmic Decision Explanation Narrative</h3>
            </div>
            <span className="text-[10px] font-mono text-slate-500 uppercase tracking-wide">TreeExplainer Synthesis</span>
          </div>
          <p className="text-xs text-slate-700 leading-relaxed font-sans">
            {shapData.explanation_summary}
          </p>
        </div>
      )}

      {/* Sector Impact Drill-Down Strip */}
      {shapData && shapData.sector_explanations && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          {Object.entries(shapData.sector_explanations).map(([sec, data]) => {
            const Icon = SECTOR_ICONS[sec] || Brain;
            const isDeficit = data.net_shap_impact > 0;
            return (
              <div
                key={sec}
                onClick={() => setSelectedSectorFilter(selectedSectorFilter === sec ? 'All' : sec)}
                className={`p-3 rounded-xl border transition cursor-pointer shadow-sm ${
                  selectedSectorFilter === sec
                    ? 'bg-blue-50 border-blue-400 ring-1 ring-blue-400'
                    : 'bg-white border-slate-200 hover:border-slate-300'
                }`}
              >
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-slate-800 flex items-center gap-1.5">
                    <Icon className="w-3.5 h-3.5 text-blue-600" />
                    {sec}
                  </span>
                  <span className={`font-mono text-[11px] font-bold ${isDeficit ? 'text-rose-600' : 'text-emerald-600'}`}>
                    {isDeficit ? '+' : ''}{data.net_shap_impact}
                  </span>
                </div>
                <p className="text-[10px] text-slate-500 mt-1 truncate" title={data.dominant_factor}>
                  {data.dominant_factor}
                </p>
              </div>
            );
          })}
        </div>
      )}

      {/* View Switcher Tabs */}
      <div className="flex items-center justify-between border-b border-slate-200 pb-2">
        <div className="flex items-center gap-2">
          <button
            onClick={() => setViewMode('waterfall')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
              viewMode === 'waterfall' ? 'bg-blue-600 text-white shadow-sm' : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
            }`}
          >
            SHAP Waterfall Progression
          </button>
          <button
            onClick={() => setViewMode('table')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
              viewMode === 'table' ? 'bg-blue-600 text-white shadow-sm' : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
            }`}
          >
            All Feature Attributions ({shapData?.feature_contributions ? Object.keys(shapData.feature_contributions).length : 32})
          </button>
          <button
            onClick={() => setViewMode('global')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
              viewMode === 'global' ? 'bg-blue-600 text-white shadow-sm' : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
            }`}
          >
            District Systemic Bottlenecks
          </button>
        </div>

        {selectedSectorFilter !== 'All' && (
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-500">Filtering Sector:</span>
            <span className="text-xs px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200 font-semibold flex items-center gap-1">
              {selectedSectorFilter}
              <button onClick={() => setSelectedSectorFilter('All')} className="hover:text-blue-900">×</button>
            </span>
          </div>
        )}
      </div>

      {/* Main View Area */}
      {viewMode === 'waterfall' && shapData && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Interactive SHAP Waterfall Progression */}
          <div className="lg:col-span-2 bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div>
                <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
                  <BarChart3 className="w-4 h-4 text-blue-600" />
                  SHAP Waterfall Step Progression (Base &rarr; Final Priority)
                </h3>
                <p className="text-xs text-slate-500">
                  Visual breakdown demonstrating how local amenity deficits and strengths drive the priority score
                </p>
              </div>
              <span className="text-[10px] font-mono text-slate-600 bg-slate-100 px-2 py-1 rounded border border-slate-200">
                Unit: Score Points (0–100)
              </span>
            </div>

            {/* Custom Interactive Waterfall Stack */}
            <div className="space-y-2 pt-2">
              {shapData.waterfall_data.map((step, idx) => {
                const isBase = step.type === 'base';
                const isTotal = step.type === 'total';
                const isPos = step.delta > 0;
                return (
                  <div
                    key={idx}
                    className="p-2.5 rounded-xl bg-slate-50 border border-slate-200 hover:border-slate-300 flex items-center justify-between text-xs transition"
                  >
                    <div className="flex items-center gap-2.5 min-w-[220px]">
                      <span className={`w-6 h-6 rounded-lg flex items-center justify-center text-[10px] font-bold ${
                        isBase ? 'bg-slate-200 text-slate-700' :
                        isTotal ? 'bg-blue-100 text-blue-800 border border-blue-200' :
                        isPos ? 'bg-rose-100 text-rose-800 border border-rose-200' : 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                      }`}>
                        {idx}
                      </span>
                      <div>
                        <span className="text-slate-900 font-medium block">{step.name}</span>
                        <span className="text-[10px] text-slate-500 font-mono">
                          {isBase ? 'District Baseline' : isTotal ? 'Predicted Priority Deficit' : step.sector}
                        </span>
                      </div>
                    </div>

                    {/* Visual Bar Indicator */}
                    <div className="flex-1 mx-4 hidden sm:block">
                      <div className="w-full bg-slate-200 rounded-full h-2 relative overflow-hidden">
                        <div
                          className={`h-full rounded-full transition-all duration-300 ${
                            isBase ? 'bg-slate-400' :
                            isTotal ? 'bg-blue-600' :
                            isPos ? 'bg-rose-500' : 'bg-emerald-500'
                          }`}
                          style={{
                            width: `${Math.min(100, Math.max(5, step.cumulative))}%`
                          }}
                        />
                      </div>
                    </div>

                    {/* Step Values */}
                    <div className="text-right min-w-[130px]">
                      <span className={`font-mono text-xs font-bold block ${
                        isBase ? 'text-slate-700' :
                        isTotal ? 'text-blue-700 text-sm' :
                        isPos ? 'text-rose-600' : 'text-emerald-600'
                      }`}>
                        {!isBase && !isTotal ? (isPos ? `+${step.delta.toFixed(2)}` : `${step.delta.toFixed(2)}`) : ''}
                        {isBase ? `${step.delta.toFixed(2)}` : ''}
                        {isTotal ? `${step.cumulative.toFixed(2)} pts` : ''}
                      </span>
                      <span className="text-[10px] text-slate-500 font-mono">
                        Running: {step.cumulative.toFixed(2)}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Dual Factor Columns: Deficits vs Assets */}
          <div className="space-y-4">
            {/* Top Deficits (Positive SHAP) */}
            <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-sm space-y-3">
              <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                <div className="flex items-center gap-1.5">
                  <ShieldAlert className="w-4 h-4 text-rose-600" />
                  <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wider">Top Deficits (Escalating Priority)</h3>
                </div>
                <span className="text-[10px] font-mono text-rose-700 bg-rose-50 px-1.5 py-0.5 rounded border border-rose-200 font-semibold">
                  &phi; &gt; 0
                </span>
              </div>

              <div className="space-y-2">
                {shapData.positive_contributions.slice(0, 4).map((f) => (
                  <div key={f.feature} className="p-2.5 rounded-lg bg-rose-50/70 border border-rose-200 text-xs space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-900">{f.label}</span>
                      <span className="font-mono font-bold text-rose-600">+{f.shap_value.toFixed(2)}</span>
                    </div>
                    <p className="text-[11px] text-slate-600 leading-relaxed">
                      {f.description}
                    </p>
                  </div>
                ))}
              </div>
            </div>

            {/* Top Strengths (Negative SHAP) */}
            <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-sm space-y-3">
              <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                <div className="flex items-center gap-1.5">
                  <ShieldCheck className="w-4 h-4 text-emerald-600" />
                  <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wider">Existing Assets (Mitigating Deficit)</h3>
                </div>
                <span className="text-[10px] font-mono text-emerald-700 bg-emerald-50 px-1.5 py-0.5 rounded border border-emerald-200 font-semibold">
                  &phi; &lt; 0
                </span>
              </div>

              <div className="space-y-2">
                {shapData.negative_contributions.slice(0, 4).map((f) => (
                  <div key={f.feature} className="p-2.5 rounded-lg bg-emerald-50/70 border border-emerald-200 text-xs space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-900">{f.label}</span>
                      <span className="font-mono font-bold text-emerald-600">{f.shap_value.toFixed(2)}</span>
                    </div>
                    <p className="text-[11px] text-slate-600 leading-relaxed">
                      {f.description}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Feature Attribution Full Table View */}
      {viewMode === 'table' && (
        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">Complete Feature Contribution Table</h3>
              <p className="text-xs text-slate-500">
                Full 32-feature vector for {shapData?.village_name} with actual Census indicators and exact SHAP attributions
              </p>
            </div>
            <span className="text-xs font-mono text-slate-500">
              Showing {allContributions.length} indicators
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-slate-600 font-medium">
                  <th className="py-2.5 px-3">Indicator Label</th>
                  <th className="py-2.5 px-3">Sector</th>
                  <th className="py-2.5 px-3 text-right">Actual Census Value</th>
                  <th className="py-2.5 px-3 text-right">SHAP Value (&phi;)</th>
                  <th className="py-2.5 px-3">Impact Direction</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {allContributions.map((c) => (
                  <tr key={c.feature} className="hover:bg-slate-50 transition">
                    <td className="py-2.5 px-3 font-medium text-slate-900">{c.label}</td>
                    <td className="py-2.5 px-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-semibold border ${SECTOR_COLORS[c.sector] || 'bg-slate-100 text-slate-700'}`}>
                        {c.sector}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono text-slate-800">
                      {typeof c.actual_value === 'number' ? c.actual_value.toLocaleString() : c.actual_value} {c.unit}
                    </td>
                    <td className={`py-2.5 px-3 text-right font-mono font-bold ${c.shap_value > 0 ? 'text-rose-600' : 'text-emerald-600'}`}>
                      {c.shap_value > 0 ? '+' : ''}{c.shap_value.toFixed(3)}
                    </td>
                    <td className="py-2.5 px-3 text-slate-500 text-[11px]">
                      {c.impact}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Global District Bottlenecks View */}
      {viewMode === 'global' && globalShap && (
        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">Systemic District-Wide Deficit Bottlenecks</h3>
              <p className="text-xs text-slate-500">
                Mean Absolute SHAP Impact across surveyed rural villages in Nagpur District • Identifies highest systemic return on budget investment
              </p>
            </div>
            <span className="text-xs px-2.5 py-1 rounded bg-blue-50 text-blue-700 border border-blue-200 font-mono font-medium">
              Sample: {globalShap.sample_size} Rural Villages
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {globalShap.global_importance_ranking.map((item, idx) => (
              <div
                key={item.feature}
                className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-2 hover:border-slate-300 shadow-sm transition"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-slate-900">#{idx + 1} {item.label}</span>
                  <span className="font-mono text-xs font-bold text-blue-700">
                    &plusmn;{item.mean_abs_shap} pts
                  </span>
                </div>
                <div className="flex justify-between text-xs text-slate-500">
                  <span>Sector:</span>
                  <span className={`px-1.5 py-0.2 rounded text-[10px] font-semibold border ${SECTOR_COLORS[item.sector] || 'bg-slate-100 text-slate-700'}`}>
                    {item.sector}
                  </span>
                </div>
                <div className="flex justify-between text-xs text-slate-500">
                  <span>Villages Suffering Deficit:</span>
                  <span className="text-rose-600 font-semibold">{item.villages_affected_pct}%</span>
                </div>
                <p className="text-[11px] text-slate-600 italic pt-1 border-t border-slate-200">
                  {item.policy_recommendation}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
