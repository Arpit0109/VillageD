import React, { useState, useEffect } from 'react';
import {
  Sliders,
  DollarSign,
  TrendingDown,
  Users,
  Building2,
  CheckCircle2,
  RefreshCw,
  Award,
  Sparkles,
  AlertCircle,
  HelpCircle,
  Check,
  X,
  ShieldAlert,
  ArrowRight,
  PieChart as PieIcon,
  BarChart3,
  Layers,
  Table,
  Target,
  FileSpreadsheet,
  AlertTriangle
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend
} from 'recharts';
import StatCard from '../components/StatCard';
import ChartCard from '../components/ChartCard';
import DataTable from '../components/DataTable';
import PriorityBadge from '../components/PriorityBadge';
import LoadingSpinner from '../components/LoadingSpinner';
import { runOptimization, getVillages, getTalukas, compareScenarios } from '../services/api';

const PRESET_BUDGETS = [
  { label: '₹30 Lakh', inr: 3000000, lakhs: 30.0, subtitle: 'Conservative' },
  { label: '₹50 Lakh', inr: 5000000, lakhs: 50.0, subtitle: 'Baseline' },
  { label: '₹75 Lakh', inr: 7500000, lakhs: 75.0, subtitle: 'Accelerated' },
  { label: '₹1 Crore', inr: 10000000, lakhs: 100.0, subtitle: 'Saturation' },
  { label: '₹2 Crore', inr: 20000000, lakhs: 200.0, subtitle: 'District Mega-Grant' },
];

const SECTORS = ['All', 'Water', 'Roads', 'Education', 'Healthcare', 'Sanitation', 'Electricity'];

const SECTOR_PALETTE = {
  Water: '#2563eb',
  Roads: '#0891b2',
  Sanitation: '#7c3aed',
  Healthcare: '#dc2626',
  Education: '#16a34a',
  Electricity: '#d97706',
  Other: '#64748b',
};

function formatApiError(err) {
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map((item) => item.msg || String(item)).join('; ');
  return err?.message || 'Request failed. Please try again.';
}

export default function BudgetOptimizerPage({ setSelectedVillage }) {
  // Input parameters
  const [budgetInr, setBudgetInr] = useState(5000000); // in INR (₹50 Lakhs)
  const [selectedVillageId, setSelectedVillageId] = useState('All');
  const [selectedSector, setSelectedSector] = useState('All');
  const [minPriority, setMinPriority] = useState('All');
  const [maxProjects, setMaxProjects] = useState('');
  const [enforceDependencies, setEnforceDependencies] = useState(true);
  const [enforceMutualExclusion, setEnforceMutualExclusion] = useState(false);

  // Sector weights
  const [weights, setWeights] = useState({
    water: 0.25,
    roads: 0.20,
    sanitation: 0.18,
    healthcare: 0.17,
    education: 0.10,
    electricity: 0.10,
  });

  // Reference data
  const [villages, setVillages] = useState([]);
  const [talukas, setTalukas] = useState([]);
  const [loading, setLoading] = useState(false);
  const [optimizationError, setOptimizationError] = useState('');
  const [scenarioError, setScenarioError] = useState('');
  const [result, setResult] = useState(null);
  const [activeTab, setActiveTab] = useState('selected'); // 'selected', 'rejected', 'analytics', 'scenarios'

  // Scenario Simulator State
  const [customBudgets, setCustomBudgets] = useState('3000000, 5000000, 10000000');
  const [scenarioData, setScenarioData] = useState(null);
  const [scenarioLoading, setScenarioLoading] = useState(false);

  useEffect(() => {
    fetchAuxiliaryData();
    handleOptimize();
  }, []);

  const fetchAuxiliaryData = async () => {
    try {
      const [vRes, tRes] = await Promise.all([
        getVillages({ limit: 150 }),
        getTalukas()
      ]);
      setVillages(vRes.data?.items || vRes.data || []);
      setTalukas(tRes.data || []);
    } catch (err) {
      console.error('Failed to load auxiliary data:', err);
    }
  };

  const handlePresetSelect = (inr) => {
    setBudgetInr(inr);
  };

  const handleOptimize = async () => {
    const amount = Number(budgetInr);
    const cap = maxProjects === '' ? null : Number(maxProjects);
    setOptimizationError('');
    if (!Number.isFinite(amount) || amount < 0) {
      setOptimizationError('Enter a valid non-negative budget in INR.');
      return;
    }
    if (cap !== null && (!Number.isInteger(cap) || cap < 1 || cap > 100)) {
      setOptimizationError('Maximum projects must be an integer between 1 and 100.');
      return;
    }
    setResult(null);
    setLoading(true);
    try {
      const payload = {
        budget_inr: amount,
        village_id: selectedVillageId !== 'All' ? parseInt(selectedVillageId, 10) : null,
        sector_filter: selectedSector,
        min_priority: minPriority !== 'All' ? parseInt(minPriority, 10) : null,
        max_projects: cap,
        sector_weights: weights,
        enforce_dependencies: enforceDependencies,
        enforce_mutual_exclusion: enforceMutualExclusion,
        save_to_db: true,
      };

      const res = await runOptimization(payload);
      setResult(res.data);
    } catch (err) {
      console.error('Optimization execution failed:', err);
      setOptimizationError(formatApiError(err));
    } finally {
      setLoading(false);
    }
  };

  const handleRunScenariosComparison = async () => {
    setScenarioError('');
    setScenarioLoading(true);
    try {
      const parsedBudgets = customBudgets
        .split(',')
        .map((s) => s.trim() ? Number(s.trim()) : NaN);
      if (!parsedBudgets.length || parsedBudgets.some((n) => !Number.isFinite(n) || n <= 0)) {
        setScenarioError('Enter valid positive budgets separated by commas.');
        return;
      }

      const res = await compareScenarios({
        budgets: parsedBudgets,
        taluka: 'All',
        save_to_db: true,
      });
      setScenarioData(res.data);
    } catch (err) {
      console.error('Scenario comparison failed:', err);
      setScenarioError(formatApiError(err));
    } finally {
      setScenarioLoading(false);
    }
  };

  const handleWeightChange = (sector, val) => {
    setWeights((prev) => ({ ...prev, [sector]: parseFloat(val) }));
  };

  const selectedProjects = result?.selected_projects || [];
  const rejectedProjects = result?.rejected_projects || [];
  const budgetLakhs = (budgetInr / 100000.0).toFixed(1);

  // Sector Pie Data
  const pieSectorData = result?.sector_breakdown
    ? Object.entries(result.sector_breakdown).map(([sector, amount]) => ({
      name: sector,
      value: amount,
      sectorKey: sector,
    }))
    : [];

  // Selected Projects Table Columns
  const selectedColumns = [
    {
      key: 'name',
      label: 'Selected Project Title',
      render: (p) => (
        <div>
          <strong className="text-slate-900 font-semibold block">{p.name}</strong>
          <span className="text-[11px] text-slate-500">
            {p.village_name} ({p.taluka}) • Code: {p.project_code || `#${p.id}`}
          </span>
        </div>
      ),
    },
    {
      key: 'sector',
      label: 'Sector',
      render: (p) => (
        <span
          className="px-2 py-0.5 rounded text-[10px] font-semibold"
          style={{
            backgroundColor: `${SECTOR_PALETTE[p.sector] || '#2563eb'}15`,
            color: SECTOR_PALETTE[p.sector] || '#2563eb',
            border: `1px solid ${SECTOR_PALETTE[p.sector] || '#2563eb'}30`,
          }}
        >
          {p.sector}
        </span>
      ),
    },
    {
      key: 'estimated_cost',
      label: 'Allocated Budget',
      align: 'right',
      sortable: true,
      render: (p) => (
        <div>
          <strong className="text-emerald-700 font-mono block text-xs">
            ₹{p.estimated_cost_inr ? p.estimated_cost_inr.toLocaleString('en-IN') : (p.estimated_cost * 100000).toLocaleString('en-IN')}
          </strong>
          <span className="text-[10px] text-slate-400 font-mono">
            (₹{Number(p.estimated_cost ?? 0).toFixed(1)}L)
          </span>
        </div>
      ),
    },
    {
      key: 'priority',
      label: 'Need Priority',
      align: 'center',
      render: (p) => <PriorityBadge category={(p.priority ?? 3) >= 5 ? "Critical" : (p.priority ?? 3) >= 4 ? "High" : (p.priority ?? 3) >= 3 ? "Medium" : "Low"} score={p.priority_score ?? (p.priority ?? 3) * 20} />,
    },
    {
      key: 'estimated_beneficiaries',
      label: 'Beneficiaries',
      align: 'right',
      render: (p) => (
        <span className="text-slate-800 font-mono font-medium">
          {p.estimated_beneficiaries?.toLocaleString()}
        </span>
      ),
    },
    {
      key: 'expected_impact',
      label: 'Impact Score',
      align: 'center',
      render: (p) => (
        <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-blue-50 text-blue-700 border border-blue-200">
          {Number(p.expected_impact ?? 75).toFixed(0)}/100
        </span>
      ),
    },
    {
      key: 'benefit_cost_ratio',
      label: 'BCR Gain',
      align: 'right',
      sortable: true,
      render: (p) => <span className="text-blue-700 font-mono font-bold">{p.benefit_cost_ratio ?? 0}x</span>,
    },
  ];

  // Rejected Projects Table Columns
  const rejectedColumns = [
    {
      key: 'name',
      label: 'Unfunded Project',
      render: (p) => (
        <div>
          <strong className="text-slate-900 font-semibold block">{p.name}</strong>
          <span className="text-[11px] text-slate-500">
            {p.village_name} ({p.taluka})
          </span>
        </div>
      ),
    },
    {
      key: 'sector',
      label: 'Sector',
      render: (p) => (
        <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-slate-100 text-slate-700 border border-slate-200">
          {p.sector}
        </span>
      ),
    },
    {
      key: 'estimated_cost',
      label: 'Requested Cost',
      align: 'right',
      render: (p) => (
        <span className="text-slate-700 font-mono">
          ₹{p.estimated_cost_inr ? p.estimated_cost_inr.toLocaleString('en-IN') : (p.estimated_cost * 100000).toLocaleString('en-IN')}
        </span>
      ),
    },
    {
      key: 'priority',
      label: 'Priority',
      align: 'center',
      render: (p) => <span className="font-mono text-slate-600">Level {p.priority || 3}</span>,
    },
    {
      key: 'rejection_reason',
      label: 'Specific Mathematical Rejection Reason',
      render: (p) => (
        <div className="flex items-start gap-1.5 max-w-md">
          <AlertCircle className="w-3.5 h-3.5 text-amber-600 shrink-0 mt-0.5" />
          <span className="text-slate-700 text-[11px] leading-tight">
            {p.rejection_reason || 'Exceeds budget envelope constraints'}
          </span>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <div className="flex items-center gap-2">
            <span className="p-2 rounded-lg bg-blue-50 border border-blue-200 text-blue-600">
              <Sliders className="w-5 h-5" />
            </span>
            <div>
              <h1 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
                Google OR-Tools Capital Budget Optimizer
              </h1>
              <p className="text-xs text-slate-500">
                Mixed-Integer Linear Programming (0-1 Knapsack) • Real PostgreSQL Database Allocation Engine
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span className="px-2.5 py-1 rounded-full text-xs font-mono font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
            Solver: {loading ? 'SOLVING' : (result?.solver_status || 'NOT RUN')}
          </span>
        </div>
      </div>

      {/* Preset Budget Envelopes */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-2">
        <label className="text-xs font-semibold text-slate-700 uppercase tracking-wider block">
          Quick Budget Sanction Presets:
        </label>
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
          {PRESET_BUDGETS.map((pb) => {
            const isSelected = Math.abs(budgetInr - pb.inr) < 1000;
            return (
              <button
                key={pb.label}
                type="button"
                onClick={() => handlePresetSelect(pb.inr)}
                className={`p-3 rounded-xl border text-left transition ${isSelected
                    ? 'bg-blue-50 border-blue-500 text-blue-900 shadow-sm ring-1 ring-blue-500/30'
                    : 'bg-white border-slate-200 text-slate-700 hover:border-slate-300 hover:bg-slate-50'
                  }`}
              >
                <div className="flex items-center justify-between">
                  <strong className="text-sm font-bold text-slate-900">{pb.label}</strong>
                  {isSelected && <span className="w-2 h-2 rounded-full bg-blue-600"></span>}
                </div>
                <p className="text-[11px] text-slate-500 mt-0.5">{pb.subtitle}</p>
              </button>
            );
          })}
        </div>
      </div>

      {/* Main Optimization Parameters Suite */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <Target className="w-4 h-4 text-blue-600" />
            <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
              Optimization Constraints & Target Parameters
            </h3>
          </div>
          <button
            onClick={handleOptimize}
            disabled={loading}
            className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shadow-sm transition flex items-center gap-1.5 disabled:opacity-50"
          >
            {loading ? (
              <>
                <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                Solving OR-Tools MIP...
              </>
            ) : (
              <>
                <Sparkles className="w-3.5 h-3.5" />
                Run Optimization
              </>
            )}
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {/* Budget Input in INR */}
          <div className="space-y-1">
            <label className="text-xs font-semibold text-slate-700 block">
              Available Budget (₹) <span className="text-rose-500">*</span>
            </label>
            <div className="relative">
              <span className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 font-mono text-xs">₹</span>
              <input
                type="number"
                min="0"
                step="100000"
                value={budgetInr}
                onChange={(e) => setBudgetInr(parseFloat(e.target.value) || 0)}
                className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-900 pl-7 pr-3 py-2 font-mono font-bold focus:border-blue-500 outline-none shadow-xs"
              />
            </div>
            <span className="text-[10px] text-slate-500 font-mono">
              = ₹{(budgetInr / 100000.0).toFixed(1)} Lakhs
            </span>
          </div>

          {/* Village Filter */}
          <div className="space-y-1">
            <label className="text-xs font-semibold text-slate-700 block">Target Village Scope</label>
            <select
              value={selectedVillageId}
              onChange={(e) => setSelectedVillageId(e.target.value)}
              className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-800 px-3 py-2 focus:border-blue-500 outline-none shadow-xs"
            >
              <option value="All">All Eligible Nagpur Rural Villages</option>
              {villages.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.village_name} ({v.sub_district || v.taluka_name})
                </option>
              ))}
            </select>
          </div>

          {/* Sector Filter */}
          <div className="space-y-1">
            <label className="text-xs font-semibold text-slate-700 block">Development Sector</label>
            <select
              value={selectedSector}
              onChange={(e) => setSelectedSector(e.target.value)}
              className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-800 px-3 py-2 focus:border-blue-500 outline-none shadow-xs"
            >
              {SECTORS.map((s) => (
                <option key={s} value={s}>{s === 'All' ? 'All Sectors' : s}</option>
              ))}
            </select>
          </div>

          {/* Min Priority */}
          <div className="space-y-1">
            <label className="text-xs font-semibold text-slate-700 block">Min Priority Filter</label>
            <select
              value={minPriority}
              onChange={(e) => setMinPriority(e.target.value)}
              className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-800 px-3 py-2 focus:border-blue-500 outline-none shadow-xs"
            >
              <option value="All">All Priorities (1–5)</option>
              <option value="4">High & Critical (Level 4+)</option>
              <option value="3">Medium & Above (Level 3+)</option>
              <option value="5">Critical Only (Level 5)</option>
            </select>
          </div>

          {/* Max Projects Cap */}
          <div className="space-y-1">
            <label className="text-xs font-semibold text-slate-700 block">Max Projects (Optional)</label>
            <input
              type="number"
              min="1"
              max="100"
              placeholder="No limit"
              value={maxProjects}
              onChange={(e) => setMaxProjects(e.target.value)}
              className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-900 px-3 py-2 focus:border-blue-500 outline-none shadow-xs font-mono"
            />
          </div>
        </div>

        {/* Technical Constraints Toggles */}
        <div className="pt-2 border-t border-slate-100 flex flex-wrap gap-6 text-xs text-slate-700">
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={enforceDependencies}
              onChange={(e) => setEnforceDependencies(e.target.checked)}
              className="w-4 h-4 text-blue-600 rounded border-slate-300 focus:ring-blue-500 cursor-pointer"
            />
            <span className="font-medium">Enforce Prerequisite Dependencies (e.g. Filtration needs Pipeline)</span>
          </label>

          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={enforceMutualExclusion}
              onChange={(e) => setEnforceMutualExclusion(e.target.checked)}
              className="w-4 h-4 text-blue-600 rounded border-slate-300 focus:ring-blue-500 cursor-pointer"
            />
            <span className="font-medium">Village-Sector Mutual Exclusion (Max 1 project per sector per village)</span>
          </label>
        </div>
      </div>

      {optimizationError && (
        <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
          {optimizationError}
        </div>
      )}

      {/* Dynamic Results Summary KPIs */}
      {result && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">
          <StatCard
            title="Available Budget"
            value={`₹${Number(result.available_budget_lakhs ?? (result.available_budget / 100000.0)).toFixed(1)}L`}
            subtitle={`₹${Number(result.available_budget).toLocaleString('en-IN')}`}
            icon={DollarSign}
            color="blue"
          />
          <StatCard
            title="Allocated Budget"
            value={`₹${Number(result.total_cost ?? (result.total_allocated_budget / 100000.0)).toFixed(1)}L`}
            subtitle={`${result.budget_utilization_pct || 0}% Utilized`}
            icon={CheckCircle2}
            color="emerald"
          />
          <StatCard
            title="Remaining Buffer"
            value={`₹${Number(result.remaining_budget_lakhs ?? (result.remaining_budget / 100000.0)).toFixed(1)}L`}
            subtitle="Unspent Balance"
            icon={TrendingDown}
            color="slate"
          />
          <StatCard
            title="Selected Projects"
            value={result.total_selected_projects || selectedProjects.length}
            subtitle={`of ${selectedProjects.length + rejectedProjects.length} evaluated`}
            icon={Award}
            color="teal"
          />
          <StatCard
            title="Beneficiaries"
            value={(result.total_expected_beneficiaries || 0).toLocaleString()}
            subtitle="Citizens Covered"
            icon={Users}
            color="cyan"
          />
          <StatCard
            title="Estimated Benefit"
            value={Number(result.total_estimated_benefit ?? result.objective_value ?? 0).toFixed(0)}
            subtitle="MIP Objective ROI"
            icon={Sparkles}
            color="amber"
          />
        </div>
      )}

      {/* Visual Analytics Grid (4 Dynamic Charts) */}
      {result && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Chart 1: Sector Budget Allocation */}
          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-3">
            <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider flex items-center gap-1.5">
              <PieIcon className="w-3.5 h-3.5 text-blue-600" />
              Budget Allocation by Sector (₹ Lakhs)
            </h4>
            <div className="h-60 w-full">
              {pieSectorData.length > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={pieSectorData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={50}
                      outerRadius={80}
                      paddingAngle={3}
                    >
                      {pieSectorData.map((entry, index) => (
                        <Cell
                          key={`cell-${index}`}
                          fill={SECTOR_PALETTE[entry.sectorKey] || '#2563eb'}
                        />
                      ))}
                    </Pie>
                    <Tooltip
                      formatter={(val) => `₹${val} Lakhs`}
                      contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', fontSize: '11px' }}
                    />
                    <Legend wrapperStyle={{ fontSize: '11px' }} />
                  </PieChart>
                </ResponsiveContainer>
              ) : (
                <div className="h-full flex items-center justify-center text-xs text-slate-400">
                  No projects selected in this envelope.
                </div>
              )}
            </div>
          </div>

          {/* Chart 2: Selected vs Rejected Comparison */}
          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-3">
            <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider flex items-center gap-1.5">
              <BarChart3 className="w-3.5 h-3.5 text-emerald-600" />
              Selected vs Rejected Projects
            </h4>
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={result?.charts_data?.selected_vs_rejected || [
                    { name: 'Selected', count: selectedProjects.length },
                    { name: 'Rejected', count: rejectedProjects.length },
                  ]}
                  margin={{ top: 10, right: 10, left: -20, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" stroke="#64748b" fontSize={11} />
                  <YAxis stroke="#64748b" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', fontSize: '11px' }} />
                  <Bar dataKey="count" fill="#2563eb" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Chart 3: Available vs Allocated vs Remaining */}
          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-3">
            <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider flex items-center gap-1.5">
              <DollarSign className="w-3.5 h-3.5 text-blue-600" />
              Available vs Allocated vs Remaining Budget (₹ Lakhs)
            </h4>
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={[
                    { name: 'Available', amount: result.available_budget_lakhs },
                    { name: 'Allocated', amount: result.total_cost },
                    { name: 'Remaining', amount: result.remaining_budget_lakhs },
                  ]}
                  margin={{ top: 10, right: 10, left: -10, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" stroke="#64748b" fontSize={11} />
                  <YAxis stroke="#64748b" fontSize={11} />
                  <Tooltip formatter={(val) => `₹${val} Lakhs`} contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', fontSize: '11px' }} />
                  <Bar dataKey="amount" fill="#059669" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Chart 4: Beneficiaries by Sector */}
          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-3">
            <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider flex items-center gap-1.5">
              <Users className="w-3.5 h-3.5 text-purple-600" />
              Expected Beneficiaries by Sector
            </h4>
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={result?.charts_data?.beneficiaries_by_sector || []}
                  margin={{ top: 10, right: 10, left: -10, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="sector" stroke="#64748b" fontSize={11} />
                  <YAxis stroke="#64748b" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', fontSize: '11px' }} />
                  <Bar dataKey="beneficiaries" fill="#7c3aed" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* Tabs & Detail Tables Navigation */}
      <div className="space-y-4">
        <div className="flex border-b border-slate-200 gap-2">
          <button
            onClick={() => setActiveTab('selected')}
            className={`pb-2 text-xs font-bold transition flex items-center gap-1.5 border-b-2 ${activeTab === 'selected'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
              }`}
          >
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            Selected Projects ({selectedProjects.length})
          </button>

          <button
            onClick={() => setActiveTab('rejected')}
            className={`pb-2 text-xs font-bold transition flex items-center gap-1.5 border-b-2 ${activeTab === 'rejected'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
              }`}
          >
            <AlertCircle className="w-4 h-4 text-amber-600" />
            Rejected Projects ({rejectedProjects.length})
          </button>

          <button
            onClick={() => {
              setActiveTab('scenarios');
              if (!scenarioData) handleRunScenariosComparison();
            }}
            className={`pb-2 text-xs font-bold transition flex items-center gap-1.5 border-b-2 ${activeTab === 'scenarios'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
              }`}
          >
            <Layers className="w-4 h-4 text-purple-600" />
            What-If Multi-Budget Simulator
          </button>
        </div>

        {/* Tab 1: Selected Projects Table */}
        {activeTab === 'selected' && (
          <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden p-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h3 className="text-sm font-bold text-slate-900">
                Optimal Selected Project Portfolio ({selectedProjects.length} Schemes Funded)
              </h3>
              <span className="text-xs text-slate-500 font-mono">
                Total Allocated: ₹{result?.total_cost || 0} Lakhs
              </span>
            </div>
            <DataTable
              data={selectedProjects}
              columns={selectedColumns}
              pageSize={15}
            />
          </div>
        )}

        {/* Tab 2: Rejected Projects Table with Detailed Reasons */}
        {activeTab === 'rejected' && (
          <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden p-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h3 className="text-sm font-bold text-slate-900">
                Unallocated Projects & Specific Exclusion Causes ({rejectedProjects.length} Schemes)
              </h3>
              <span className="text-xs text-amber-700 bg-amber-50 px-2 py-0.5 rounded border border-amber-200 font-medium">
                Transparent Solver Audit Log
              </span>
            </div>
            <DataTable
              data={rejectedProjects}
              columns={rejectedColumns}
              pageSize={15}
            />
          </div>
        )}

        {/* Tab 3: What-If Multi-Budget Simulator */}
        {activeTab === 'scenarios' && (
          <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-5 space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 pb-3">
              <div>
                <h3 className="text-base font-bold text-slate-900">What-If Multi-Budget Scenario Engine</h3>
                <p className="text-xs text-slate-500">
                  Enter multiple budgets (in ₹ or Lakhs). Re-executes OR-Tools MIP solver separately for each scenario.
                </p>
              </div>

              <div className="flex items-center gap-2">
                <input
                  type="text"
                  placeholder="3000000, 5000000, 10000000"
                  value={customBudgets}
                  onChange={(e) => setCustomBudgets(e.target.value)}
                  className="bg-white border border-slate-300 rounded-lg text-xs text-slate-900 px-3 py-1.5 focus:border-blue-500 outline-none font-mono shadow-xs w-64"
                />
                <button
                  onClick={handleRunScenariosComparison}
                  disabled={scenarioLoading}
                  className="px-3.5 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shadow-xs flex items-center gap-1.5 transition disabled:opacity-50"
                >
                  {scenarioLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
                  Run Simulator
                </button>
              </div>
            </div>

            {scenarioError && (
              <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">{scenarioError}</div>
            )}
            {/* Scenario Comparative Cards */}
            {scenarioData?.scenarios && (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                {scenarioData.scenarios.map((sc) => (
                  <div key={sc.scenario_name} className="p-4 rounded-xl border border-slate-200 bg-slate-50/50 space-y-3">
                    <div className="flex items-start justify-between">
                      <div>
                        <span className="text-[10px] font-mono text-slate-500 uppercase font-semibold">
                          {sc.label || sc.scenario_name}
                        </span>
                        <h4 className="text-base font-bold text-slate-900 mt-0.5">₹{sc.budget_lakhs} Lakhs</h4>
                      </div>
                      <span className="text-xs font-mono px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 font-semibold border border-blue-200">
                        {sc.selected_projects_count} Schemes
                      </span>
                    </div>

                    <div className="space-y-1 text-xs">
                      <div className="flex justify-between text-slate-600">
                        <span>Actual Cost:</span>
                        <strong className="text-slate-900 font-mono">₹{sc.total_cost}L</strong>
                      </div>
                      <div className="flex justify-between text-slate-600">
                        <span>Remaining:</span>
                        <strong className="text-emerald-700 font-mono">₹{sc.remaining_budget}L</strong>
                      </div>
                      <div className="flex justify-between text-slate-600">
                        <span>Beneficiaries:</span>
                        <strong className="text-purple-700 font-mono">{sc.estimated_beneficiaries?.toLocaleString()}</strong>
                      </div>
                      <div className="flex justify-between text-slate-600">
                        <span>Benefit Score:</span>
                        <strong className="text-blue-700 font-mono">{sc.objective_value}</strong>
                      </div>
                    </div>

                    {sc.marginal_beneficiaries_gain > 0 && (
                      <div className="p-1.5 rounded bg-emerald-50 border border-emerald-200 text-[10px] text-emerald-800 font-mono font-semibold flex items-center justify-between">
                        <span>Marginal Gain:</span>
                        <span>+{sc.marginal_beneficiaries_gain.toLocaleString()} citizens</span>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}