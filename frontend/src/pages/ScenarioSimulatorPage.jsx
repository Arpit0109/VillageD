import React, { useState, useEffect, useMemo } from 'react';
import {
  Sliders,
  DollarSign,
  Users,
  TrendingUp,
  Sparkles,
  RefreshCw,
  AlertCircle,
  CheckCircle2,
  Layers,
  Table,
  Save,
  Filter,
  Info,
  ArrowRight,
  Lock,
  Unlock,
  RotateCcw,
  Target,
  BarChart3,
  Check,
  X
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  CartesianGrid,
  AreaChart,
  Area,
} from 'recharts';
import {
  runScenarioOptimization,
  comparePresetScenarios,
  getScenarios,
  getTalukas,
  getVillages,
  simulateVillage,
  simulatePolicy
} from '../services/api';

const PRESET_SCENARIOS = [
  { label: '₹30 Lakh', value: 30.0, subtitle: 'Conservative Fiscal Envelope' },
  { label: '₹50 Lakh', value: 50.0, subtitle: 'Baseline District Sanction' },
  { label: '₹75 Lakh', value: 75.0, subtitle: 'Accelerated Development' },
  { label: '₹1 Crore', value: 100.0, subtitle: 'Saturation Investment' },
];

export default function ScenarioSimulatorPage({ selectedVillage }) {
  // Mode selection: 'budget' (Phase 10), 'village' (single village), 'policy' (district mission)
  const [activeTab, setActiveTab] = useState('budget');

  // Budget What-If Simulator State
  const [budgetLakhs, setBudgetLakhs] = useState(50.0);
  const [scenarioName, setScenarioName] = useState('Custom What-If Scenario');
  const [selectedTaluka, setSelectedTaluka] = useState('All');
  const [talukas, setTalukas] = useState([]);
  const [loading, setLoading] = useState(false);
  const [comparing, setComparing] = useState(false);

  // Active scenario optimization result
  const [activeResult, setActiveResult] = useState(null);
  // Canonical scenarios comparison matrix
  const [comparisonData, setComparisonData] = useState(null);
  // Project overrides state: Map of projectId -> { estimated_cost, priority_score, estimated_beneficiaries, expected_impact, is_eligible }
  const [projectOverrides, setProjectOverrides] = useState({});
  const [saveSuccessMsg, setSaveSuccessMsg] = useState('');

  // Legacy single village & policy state
  const [villages, setVillages] = useState([]);
  const [villageId, setVillageId] = useState(selectedVillage?.id || 1);
  const [waterTarget, setWaterTarget] = useState(90.0);
  const [puccaTarget, setPuccaTarget] = useState(true);
  const [latrineTarget, setLatrineTarget] = useState(90.0);
  const [phcDistTarget, setPhcDistTarget] = useState(2.0);
  const [singleResult, setSingleResult] = useState(null);
  const [policyType, setPolicyType] = useState('jal_jeevan_mission');
  const [policyTaluka, setPolicyTaluka] = useState('All');
  const [policyResult, setPolicyResult] = useState(null);

  // Initial load
  useEffect(() => {
    fetchTalukasAndVillages();
    fetchComparisonMatrix();
  }, []);

  // Run optimization whenever budget, taluka, or project overrides change
  useEffect(() => {
    if (activeTab === 'budget') {
      executeActiveOptimization();
    }
  }, [budgetLakhs, selectedTaluka, projectOverrides, activeTab]);

  const fetchTalukasAndVillages = async () => {
    try {
      const [tRes, vRes] = await Promise.all([getTalukas(), getVillages({ limit: 150 })]);
      setTalukas(tRes.data || []);
      setVillages(vRes.data || []);
      if (!selectedVillage && vRes.data?.length > 0) {
        setVillageId(vRes.data[0].id);
      }
    } catch (err) {
      console.error('Failed to load initial data:', err);
    }
  };

  const fetchComparisonMatrix = async () => {
    setComparing(true);
    try {
      const res = await comparePresetScenarios({ taluka: selectedTaluka });
      setComparisonData(res.data);
    } catch (err) {
      console.error('Failed to load comparison presets:', err);
    } finally {
      setComparing(false);
    }
  };

  const executeActiveOptimization = async (saveToDb = false) => {
    setLoading(true);
    try {
      const modificationsList = Object.entries(projectOverrides).map(([id, mods]) => ({
        id: parseInt(id, 10),
        ...mods,
      }));

      const payload = {
        scenario_name: scenarioName || `Scenario ₹${budgetLakhs} Lakh`,
        description: `What-If simulation run at ₹${budgetLakhs} Lakhs for ${selectedTaluka === 'All' ? 'entire Nagpur rural district' : selectedTaluka}.`,
        budget_lakhs: parseFloat(budgetLakhs),
        project_modifications: modificationsList,
        taluka_filter: selectedTaluka,
        save_to_db: saveToDb,
      };

      const res = await runScenarioOptimization(payload);
      setActiveResult(res.data);
      if (saveToDb) {
        setSaveSuccessMsg(`Scenario #${res.data.scenario_id} successfully saved to database!`);
        setTimeout(() => setSaveSuccessMsg(''), 4000);
      }
    } catch (err) {
      console.error('Failed to run optimization scenario:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateProjectField = (projectId, field, value) => {
    setProjectOverrides((prev) => {
      const existing = prev[projectId] || {};
      return {
        ...prev,
        [projectId]: {
          ...existing,
          [field]: value,
        },
      };
    });
  };

  const handleToggleEligibility = (projectId, currentStatus) => {
    const newStatus = !currentStatus;
    handleUpdateProjectField(projectId, 'is_eligible', newStatus);
  };

  const handleResetOverrides = () => {
    setProjectOverrides({});
  };

  const handleSelectPresetBudget = (val) => {
    setBudgetLakhs(val);
    setScenarioName(`Scenario ₹${val} Lakh`);
  };

  // Prepare comparison chart data combining canonical presets + active custom scenario
  const chartComparisonData = useMemo(() => {
    if (!comparisonData?.scenarios) return [];
    const list = comparisonData.scenarios.map((s) => ({
      name: s.scenario_name.replace('Scenario ', ''),
      budget: s.budget_lakhs,
      expenditure: s.total_cost,
      remaining: s.remaining_budget,
      beneficiaries: s.estimated_beneficiaries,
      objective: s.objective_value,
      projects: s.selected_projects_count,
    }));

    // If active scenario has a custom budget not in the presets, append it
    const isPreset = [30.0, 50.0, 75.0, 100.0].includes(parseFloat(budgetLakhs));
    if (!isPreset && activeResult) {
      list.push({
        name: `Active (₹${budgetLakhs}L)`,
        budget: activeResult.budget_lakhs,
        expenditure: activeResult.total_cost,
        remaining: activeResult.remaining_budget,
        beneficiaries: activeResult.estimated_beneficiaries,
        objective: activeResult.objective_value,
        projects: activeResult.selected_projects_count,
      });
    }

    return list;
  }, [comparisonData, activeResult, budgetLakhs]);

  // Single Village & Policy simulation handlers
  const runSingleVillageSimulation = async () => {
    setLoading(true);
    try {
      const res = await simulateVillage({
        village_id: villageId,
        modifications: {
          tap_water_coverage_pct: waterTarget,
          pucca_road_access: puccaTarget,
          latrine_coverage_pct: latrineTarget,
          distance_to_phc_km: phcDistTarget,
        },
      });
      setSingleResult(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const runPolicyMissionSimulation = async () => {
    setLoading(true);
    try {
      const res = await simulatePolicy({
        taluka: policyTaluka,
        policy_type: policyType,
        target_coverage: 95.0,
      });
      setPolicyResult(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header & Mode Switcher */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <div className="flex items-center gap-2">
            <span className="p-2 rounded-lg bg-blue-50 border border-blue-200 text-blue-600">
              <Sliders className="w-5 h-5" />
            </span>
            <div>
              <h1 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
                Advanced Budget Optimization & What-If Simulator
              </h1>
              <p className="text-xs text-slate-500">
                Google OR-Tools Binary MIP Engine • Dynamic Budgets, Custom Project Parameters & Scenario Comparisons
              </p>
            </div>
          </div>
        </div>

        {/* Tab Switcher */}
        <div className="flex rounded-lg bg-slate-100 p-1 border border-slate-200">
          <button
            onClick={() => setActiveTab('budget')}
            className={`px-3 py-1.5 rounded-md text-xs font-semibold transition ${
              activeTab === 'budget'
                ? 'bg-blue-600 text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Budget What-If & Scenarios
          </button>
          <button
            onClick={() => setActiveTab('village')}
            className={`px-3 py-1.5 rounded-md text-xs font-semibold transition ${
              activeTab === 'village'
                ? 'bg-blue-600 text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Village-Specific Simulator
          </button>
          <button
            onClick={() => setActiveTab('policy')}
            className={`px-3 py-1.5 rounded-md text-xs font-semibold transition ${
              activeTab === 'policy'
                ? 'bg-blue-600 text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            District Policy Missions
          </button>
        </div>
      </div>

      {/* Assumptions & Methodology Alert Banner */}
      <div className="bg-blue-50/80 border border-blue-200 rounded-xl p-3.5 flex items-start gap-3 text-xs shadow-sm">
        <Info className="w-4 h-4 text-blue-600 shrink-0 mt-0.5" />
        <div className="text-slate-700 leading-relaxed">
          <strong className="text-slate-900">Transparent Planning Assumption: </strong>
          Beneficiary population numbers and social objective impact scores are mathematical model estimates derived from
          Census 2011 rural village demographics and documented project intervention parameters. They indicate relative prioritization value for decision-support, not guaranteed empirical outcomes.
        </div>
      </div>

      {saveSuccessMsg && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl p-3 text-xs flex items-center gap-2 shadow-sm">
          <CheckCircle2 className="w-4 h-4 text-emerald-600" />
          <span className="font-medium">{saveSuccessMsg}</span>
        </div>
      )}

      {activeTab === 'budget' && (
        <div className="space-y-6">
          {/* Main Control Suite */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <Target className="w-4 h-4 text-blue-600" />
                <h3 className="text-sm font-bold text-slate-900">Interactive Budget Slider & Preset Scenarios</h3>
              </div>
              <div className="flex items-center gap-2">
                {loading && (
                  <span className="flex items-center gap-1.5 text-xs text-blue-600 font-medium">
                    <RefreshCw className="w-3.5 h-3.5 animate-spin text-blue-600" />
                    Solving OR-Tools MIP...
                  </span>
                )}
                <button
                  onClick={() => executeActiveOptimization(true)}
                  className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center gap-1.5 transition shadow-sm"
                >
                  <Save className="w-3.5 h-3.5" />
                  Save Scenario Run
                </button>
              </div>
            </div>

            {/* Presets Row */}
            <div>
              <span className="text-xs font-semibold text-slate-700 block mb-2 uppercase tracking-wider">
                Select Canonical Allocation Envelope:
              </span>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {PRESET_SCENARIOS.map((p) => {
                  const isSelected = Math.abs(budgetLakhs - p.value) < 0.1;
                  return (
                    <button
                      key={p.label}
                      onClick={() => handleSelectPresetBudget(p.value)}
                      className={`p-3 rounded-xl border text-left transition ${
                        isSelected
                          ? 'bg-blue-50 border-blue-500 text-blue-950 shadow-sm ring-1 ring-blue-500/30'
                          : 'bg-white border-slate-200 text-slate-700 hover:border-slate-300 hover:bg-slate-50/60'
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <strong className="text-sm font-bold text-slate-900">{p.label}</strong>
                        {isSelected && <span className="w-2 h-2 rounded-full bg-blue-600"></span>}
                      </div>
                      <p className="text-[11px] text-slate-500 mt-0.5">{p.subtitle}</p>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Continuous Slider & Taluka Filter */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 pt-2">
              <div className="sm:col-span-2 space-y-2">
                <div className="flex justify-between items-center text-xs">
                  <span className="text-slate-600 font-medium">Continuous Available Budget:</span>
                  <div className="flex items-center gap-2">
                    <span className="text-lg font-bold font-mono text-emerald-700 tabular-nums">
                      ₹{parseFloat(budgetLakhs).toFixed(1)} Lakhs
                    </span>
                    <span className="text-xs text-slate-500 font-mono">
                      (₹{(budgetLakhs * 100000).toLocaleString('en-IN')})
                    </span>
                  </div>
                </div>
                <input
                  type="range"
                  min="10"
                  max="150"
                  step="1"
                  value={budgetLakhs}
                  onChange={(e) => {
                    const val = parseFloat(e.target.value);
                    setBudgetLakhs(val);
                    setScenarioName(`Scenario ₹${val.toFixed(0)} Lakh`);
                  }}
                  className="w-full accent-blue-600 bg-slate-200 rounded-lg h-2 cursor-pointer"
                />
                <div className="flex justify-between text-[10px] text-slate-500 font-mono">
                  <span>₹10 Lakh</span>
                  <span>₹50 Lakh</span>
                  <span>₹100 Lakh (₹1 Cr)</span>
                  <span>₹150 Lakh (₹1.5 Cr)</span>
                </div>
              </div>

              {/* Taluka Selector */}
              <div className="space-y-1.5">
                <label className="text-xs text-slate-600 block font-medium">Taluka Focus Area:</label>
                <select
                  value={selectedTaluka}
                  onChange={(e) => setSelectedTaluka(e.target.value)}
                  className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-800 px-3 py-2.5 focus:outline-none focus:border-blue-500 shadow-sm"
                >
                  <option value="All">Entire Nagpur Rural District (13 Talukas)</option>
                  {talukas.map((t) => (
                    <option key={t.taluka_name} value={t.taluka_name}>
                      {t.taluka_name}
                    </option>
                  ))}
                </select>
                <p className="text-[10px] text-slate-500">Filter candidate projects to a single taluka</p>
              </div>
            </div>
          </div>

          {/* Scenario Comparison Cards Row */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
                <Layers className="w-4 h-4 text-blue-600" />
                Scenario Comparison Cards
              </h3>
              <span className="text-xs text-slate-500 font-medium">Actual OR-Tools MIP Optimization</span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {comparisonData?.scenarios?.map((card) => {
                const isCurrent = Math.abs(card.budget_lakhs - budgetLakhs) < 0.1;
                return (
                  <div
                    key={card.scenario_name}
                    className={`rounded-xl border p-4 transition space-y-3 ${
                      isCurrent
                        ? 'bg-blue-50/40 border-blue-500 shadow-sm ring-1 ring-blue-500/30'
                        : 'bg-white border-slate-200 hover:border-slate-300 hover:bg-slate-50/60 shadow-sm'
                    }`}
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <span className="text-[10px] font-mono text-slate-500 block uppercase font-medium">
                          {card.label || card.scenario_name}
                        </span>
                        <h4 className="text-base font-bold text-slate-900 mt-0.5 tabular-nums">
                          ₹{card.budget_lakhs} Lakhs
                        </h4>
                      </div>
                      <span className="text-xs font-mono px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 font-semibold border border-blue-200">
                        {card.selected_projects_count} Projects
                      </span>
                    </div>

                    {/* Progress Bar of Budget Utilization */}
                    <div className="space-y-1">
                      <div className="flex justify-between text-[11px] text-slate-600">
                        <span>Expenditure:</span>
                        <strong className="text-slate-900 font-mono tabular-nums">
                          ₹{card.total_cost}L ({card.budget_utilization_pct}%)
                        </strong>
                      </div>
                      <div className="w-full bg-slate-100 rounded-full h-1.5 overflow-hidden">
                        <div
                          className="bg-blue-600 h-1.5 rounded-full"
                          style={{ width: `${Math.min(100, card.budget_utilization_pct)}%` }}
                        ></div>
                      </div>
                      <div className="flex justify-between text-[10px] text-slate-500">
                        <span>Remaining: ₹{card.remaining_budget}L</span>
                        <span>Buffer: {(100 - card.budget_utilization_pct).toFixed(1)}%</span>
                      </div>
                    </div>

                    {/* Beneficiaries & Objective Score */}
                    <div className="grid grid-cols-2 gap-2 text-xs pt-1 border-t border-slate-100">
                      <div>
                        <span className="text-slate-500 block text-[10px]">Beneficiaries:</span>
                        <strong className="text-emerald-700 font-mono text-xs tabular-nums">
                          {card.estimated_beneficiaries.toLocaleString()}
                        </strong>
                      </div>
                      <div>
                        <span className="text-slate-500 block text-[10px]">Objective ROI:</span>
                        <strong className="text-blue-700 font-mono text-xs tabular-nums">
                          {card.objective_value}
                        </strong>
                      </div>
                    </div>

                    {/* Marginal Gain Badge */}
                    {card.marginal_beneficiaries_gain !== null && card.marginal_beneficiaries_gain > 0 && (
                      <div className="text-[10px] text-slate-600 bg-slate-50 p-1.5 rounded border border-slate-200 flex items-center justify-between font-mono">
                        <span>Marginal Gain:</span>
                        <span className="text-emerald-700 font-bold">
                          +{card.marginal_beneficiaries_gain.toLocaleString()} citizens
                        </span>
                      </div>
                    )}

                    {!isCurrent && (
                      <button
                        onClick={() => handleSelectPresetBudget(card.budget_lakhs)}
                        className="w-full py-1 text-center text-xs font-semibold text-blue-600 hover:text-blue-800 bg-blue-50 hover:bg-blue-100 rounded border border-blue-200 transition"
                      >
                        Inspect This Scenario &rarr;
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Three Comparative Analytics Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Chart 1: Budget Utilization Comparison */}
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-3">
              <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                <div className="flex items-center gap-2">
                  <BarChart3 className="w-4 h-4 text-blue-600" />
                  <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider">
                    Budget vs Expenditure (₹L)
                  </h4>
                </div>
              </div>
              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartComparisonData} margin={{ top: 10, right: 10, left: -15, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="name" stroke="#64748b" fontSize={10} />
                    <YAxis stroke="#64748b" fontSize={10} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#ffffff',
                        borderColor: '#e2e8f0',
                        color: '#0f172a',
                        borderRadius: '8px',
                        boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
                        fontSize: '11px',
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: '10px' }} />
                    <Bar dataKey="budget" name="Allocated Budget" fill="#2563eb" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="expenditure" name="Actual Expenditure" fill="#059669" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Chart 2: Estimated Beneficiary Reach */}
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-3">
              <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                <div className="flex items-center gap-2">
                  <Users className="w-4 h-4 text-emerald-600" />
                  <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider">
                    Estimated Beneficiaries
                  </h4>
                </div>
              </div>
              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={chartComparisonData} margin={{ top: 10, right: 10, left: -15, bottom: 0 }}>
                    <defs>
                      <linearGradient id="benGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#059669" stopOpacity={0.25} />
                        <stop offset="95%" stopColor="#059669" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="name" stroke="#64748b" fontSize={10} />
                    <YAxis stroke="#64748b" fontSize={10} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#ffffff',
                        borderColor: '#e2e8f0',
                        color: '#0f172a',
                        borderRadius: '8px',
                        boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
                        fontSize: '11px',
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="beneficiaries"
                      name="Beneficiaries Reached"
                      stroke="#059669"
                      strokeWidth={2}
                      fillOpacity={1}
                      fill="url(#benGrad)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Chart 3: Developmental Objective ROI */}
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-3">
              <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                <div className="flex items-center gap-2">
                  <TrendingUp className="w-4 h-4 text-cyan-600" />
                  <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider">
                    Total Social Objective Score
                  </h4>
                </div>
              </div>
              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartComparisonData} margin={{ top: 10, right: 10, left: -15, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="name" stroke="#64748b" fontSize={10} />
                    <YAxis stroke="#64748b" fontSize={10} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#ffffff',
                        borderColor: '#e2e8f0',
                        color: '#0f172a',
                        borderRadius: '8px',
                        boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
                        fontSize: '11px',
                      }}
                    />
                    <Bar dataKey="objective" name="Social Objective Score" fill="#0891b2" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Active Scenario Portfolio & Sector Breakdown */}
          {activeResult && (
            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <div>
                  <h3 className="text-base font-bold text-slate-900">
                    Active Scenario Portfolio: {activeResult.scenario_name}
                  </h3>
                  <p className="text-xs text-slate-600">
                    Expenditure: <strong className="text-slate-900">₹{activeResult.total_cost}L</strong> of ₹{activeResult.budget_lakhs}L ({activeResult.budget_utilization_pct}%) • {activeResult.selected_projects_count} Projects Selected
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs px-2.5 py-1 rounded-md bg-emerald-50 text-emerald-700 border border-emerald-200 font-mono font-semibold">
                    Status: {activeResult.solver_status}
                  </span>
                </div>
              </div>

              {/* Sector Summary Pills */}
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                {Object.entries(activeResult.sector_breakdown || {}).map(([sec, stats]) => (
                  <div key={sec} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                    <span className="text-[10px] text-slate-500 uppercase font-mono font-semibold block">{sec}</span>
                    <div className="text-sm font-bold text-slate-900 mt-0.5">₹{stats.total_cost}L</div>
                    <div className="text-[10px] text-slate-600 flex justify-between mt-1">
                      <span>{stats.count} projects</span>
                      <span className="text-emerald-700 font-mono font-medium">{stats.beneficiaries} pax</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Interactive Project Modifier & Selection Matrix Table */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 pb-3">
              <div>
                <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
                  <Table className="w-4 h-4 text-blue-600" />
                  Candidate Projects Parameters Modifier & Scenario Selection Matrix
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  Directly adjust project costs, priority scores, beneficiaries, impact, or eligibility. Modifying parameters immediately reruns optimization.
                </p>
              </div>

              {Object.keys(projectOverrides).length > 0 && (
                <button
                  onClick={handleResetOverrides}
                  className="px-3 py-1.5 rounded-lg bg-amber-50 hover:bg-amber-100 text-xs text-amber-800 border border-amber-200 flex items-center gap-1.5 transition font-semibold"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  Reset {Object.keys(projectOverrides).length} Project Overrides
                </button>
              )}
            </div>

            {/* Table */}
            <div className="overflow-x-auto max-h-[500px] border border-slate-200 rounded-lg">
              <table className="w-full text-left text-xs border-collapse">
                <thead className="bg-slate-50 text-slate-600 text-[11px] uppercase tracking-wider sticky top-0 z-10 border-b border-slate-200">
                  <tr>
                    <th className="p-3 border-b border-slate-200 font-semibold">Project / Village</th>
                    <th className="p-3 border-b border-slate-200 font-semibold">Sector</th>
                    <th className="p-3 border-b border-slate-200 font-semibold">Cost (₹L)</th>
                    <th className="p-3 border-b border-slate-200 font-semibold">Priority</th>
                    <th className="p-3 border-b border-slate-200 font-semibold">Beneficiaries</th>
                    <th className="p-3 border-b border-slate-200 font-semibold">Impact</th>
                    <th className="p-3 border-b border-slate-200 font-semibold">Eligibility</th>
                    <th className="p-3 border-b border-slate-200 text-center font-mono bg-blue-50 text-blue-800">₹30L</th>
                    <th className="p-3 border-b border-slate-200 text-center font-mono bg-blue-50 text-blue-800">₹50L</th>
                    <th className="p-3 border-b border-slate-200 text-center font-mono bg-blue-50 text-blue-800">₹75L</th>
                    <th className="p-3 border-b border-slate-200 text-center font-mono bg-blue-50 text-blue-800">₹1 Cr</th>
                    <th className="p-3 border-b border-slate-200 text-center font-mono bg-emerald-50 text-emerald-800">Active</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-sans">
                  {comparisonData?.project_selection_matrix?.map((row) => {
                    const overrides = projectOverrides[row.id] || {};
                    const currentCost = overrides.estimated_cost !== undefined ? overrides.estimated_cost : row.estimated_cost;
                    const currentPriority = overrides.priority_score !== undefined ? overrides.priority_score : row.priority_score;
                    const currentBen = overrides.estimated_beneficiaries !== undefined ? overrides.estimated_beneficiaries : row.estimated_beneficiaries;
                    const currentImpact = overrides.expected_impact !== undefined ? overrides.expected_impact : row.expected_impact;
                    const currentEligible = overrides.is_eligible !== undefined ? overrides.is_eligible : row.is_eligible;

                    const isSelectedInActive = activeResult?.selected_projects?.some((p) => p.id === row.id);

                    return (
                      <tr key={row.id} className="hover:bg-slate-50 transition">
                        <td className="p-3 max-w-xs">
                          <strong className="text-slate-900 block font-semibold line-clamp-1">{row.name}</strong>
                          <span className="text-[11px] text-slate-500">
                            {row.village_name} ({row.taluka})
                          </span>
                        </td>

                        <td className="p-3">
                          <span className="text-[10px] px-2 py-0.5 rounded font-mono font-semibold bg-slate-100 text-blue-700 border border-slate-200">
                            {row.sector}
                          </span>
                        </td>

                        {/* Cost Modifier */}
                        <td className="p-3">
                          <input
                            type="number"
                            step="0.5"
                            min="1.0"
                            value={currentCost}
                            onChange={(e) => handleUpdateProjectField(row.id, 'estimated_cost', parseFloat(e.target.value) || 0)}
                            className="w-16 bg-white border border-slate-300 rounded px-1.5 py-1 text-xs text-slate-900 font-mono focus:border-blue-500 outline-none shadow-xs"
                          />
                        </td>

                        {/* Priority Modifier */}
                        <td className="p-3">
                          <input
                            type="number"
                            step="1"
                            min="0"
                            max="100"
                            value={currentPriority}
                            onChange={(e) => handleUpdateProjectField(row.id, 'priority_score', parseFloat(e.target.value) || 0)}
                            className="w-14 bg-white border border-slate-300 rounded px-1.5 py-1 text-xs text-amber-700 font-mono focus:border-blue-500 outline-none shadow-xs"
                          />
                        </td>

                        {/* Beneficiaries Modifier */}
                        <td className="p-3">
                          <input
                            type="number"
                            step="50"
                            min="0"
                            value={currentBen}
                            onChange={(e) => handleUpdateProjectField(row.id, 'estimated_beneficiaries', parseInt(e.target.value, 10) || 0)}
                            className="w-20 bg-white border border-slate-300 rounded px-1.5 py-1 text-xs text-emerald-700 font-mono focus:border-blue-500 outline-none shadow-xs"
                          />
                        </td>

                        {/* Impact Modifier */}
                        <td className="p-3">
                          <input
                            type="number"
                            step="1"
                            min="0"
                            max="100"
                            value={currentImpact}
                            onChange={(e) => handleUpdateProjectField(row.id, 'expected_impact', parseFloat(e.target.value) || 0)}
                            className="w-14 bg-white border border-slate-300 rounded px-1.5 py-1 text-xs text-cyan-700 font-mono focus:border-blue-500 outline-none shadow-xs"
                          />
                        </td>

                        {/* Eligibility Toggle */}
                        <td className="p-3">
                          <button
                            onClick={() => handleToggleEligibility(row.id, currentEligible)}
                            className={`px-2 py-0.5 rounded text-[10px] font-semibold flex items-center gap-1 transition ${
                              currentEligible
                                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                : 'bg-rose-50 text-rose-700 border border-rose-200'
                            }`}
                          >
                            {currentEligible ? <Unlock className="w-2.5 h-2.5" /> : <Lock className="w-2.5 h-2.5" />}
                            <span>{currentEligible ? 'Eligible' : 'Ineligible'}</span>
                          </button>
                        </td>

                        {/* Scenario Selection Statuses */}
                        <td className="p-3 text-center bg-blue-50/30">
                          {row.selected_at_30L ? (
                            <Check className="w-4 h-4 text-emerald-600 mx-auto" />
                          ) : (
                            <span className="text-slate-400">-</span>
                          )}
                        </td>

                        <td className="p-3 text-center bg-blue-50/30">
                          {row.selected_at_50L ? (
                            <Check className="w-4 h-4 text-emerald-600 mx-auto" />
                          ) : (
                            <span className="text-slate-400">-</span>
                          )}
                        </td>

                        <td className="p-3 text-center bg-blue-50/30">
                          {row.selected_at_75L ? (
                            <Check className="w-4 h-4 text-emerald-600 mx-auto" />
                          ) : (
                            <span className="text-slate-400">-</span>
                          )}
                        </td>

                        <td className="p-3 text-center bg-blue-50/30">
                          {row.selected_at_100L ? (
                            <Check className="w-4 h-4 text-emerald-600 mx-auto" />
                          ) : (
                            <span className="text-slate-400">-</span>
                          )}
                        </td>

                        {/* Active Selection */}
                        <td className="p-3 text-center bg-emerald-50/40">
                          {isSelectedInActive ? (
                            <span className="px-2 py-0.5 rounded-full text-[10px] bg-emerald-100 text-emerald-800 font-bold border border-emerald-200">
                              Selected
                            </span>
                          ) : (
                            <span className="text-slate-400 text-[11px]">-</span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Mode 2: Single Village Simulator */}
      {activeTab === 'village' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
            <div className="border-b border-slate-100 pb-3">
              <label className="text-xs text-slate-600 block mb-1.5 font-medium">Select Rural Village:</label>
              <select
                value={villageId}
                onChange={(e) => setVillageId(parseInt(e.target.value, 10))}
                className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-800 px-3 py-2.5 focus:outline-none focus:border-blue-500 shadow-sm"
              >
                {villages.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.village_name} ({v.taluka_name}) - Score: {v.predicted_priority_score}
                  </option>
                ))}
              </select>
            </div>

            <p className="text-xs font-bold text-slate-900 uppercase tracking-wider text-[11px]">
              Simulate Infrastructure Upgrades
            </p>

            <div className="space-y-1">
              <div className="flex justify-between text-xs">
                <span className="text-slate-600 font-medium">Target Tap Water Coverage:</span>
                <span className="font-mono font-bold text-blue-600">{waterTarget}%</span>
              </div>
              <input
                type="range"
                min="30"
                max="100"
                step="5"
                value={waterTarget}
                onChange={(e) => setWaterTarget(parseFloat(e.target.value))}
                className="w-full accent-blue-600 bg-slate-200 rounded-lg h-1.5 cursor-pointer"
              />
            </div>

            <div className="space-y-1">
              <div className="flex justify-between text-xs">
                <span className="text-slate-600 font-medium">Target Latrine Coverage:</span>
                <span className="font-mono font-bold text-purple-600">{latrineTarget}%</span>
              </div>
              <input
                type="range"
                min="40"
                max="100"
                step="5"
                value={latrineTarget}
                onChange={(e) => setLatrineTarget(parseFloat(e.target.value))}
                className="w-full accent-purple-600 bg-slate-200 rounded-lg h-1.5 cursor-pointer"
              />
            </div>

            <div className="space-y-1">
              <div className="flex justify-between text-xs">
                <span className="text-slate-600 font-medium">Target Distance to PHC:</span>
                <span className="font-mono font-bold text-rose-600">{phcDistTarget} km</span>
              </div>
              <input
                type="range"
                min="0"
                max="15"
                step="1"
                value={phcDistTarget}
                onChange={(e) => setPhcDistTarget(parseFloat(e.target.value))}
                className="w-full accent-rose-600 bg-slate-200 rounded-lg h-1.5 cursor-pointer"
              />
            </div>

            <button
              onClick={runSingleVillageSimulation}
              className="w-full py-2.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold flex items-center justify-center gap-2 transition shadow-sm"
            >
              <Sparkles className="w-3.5 h-3.5" />
              Run Village ML Simulation
            </button>
          </div>

          <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            {singleResult ? (
              <div className="space-y-4">
                <h3 className="text-base font-bold text-slate-900">
                  Simulation Outcome: {singleResult.village_name} ({singleResult.taluka_name})
                </h3>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                    <span className="text-xs text-slate-500 block">Baseline Priority:</span>
                    <strong className="text-lg text-rose-600 font-mono tabular-nums">{singleResult.baseline_score}</strong>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                    <span className="text-xs text-slate-500 block">Simulated Score:</span>
                    <strong className="text-lg text-emerald-600 font-mono tabular-nums">{singleResult.simulated_score}</strong>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                    <span className="text-xs text-slate-500 block">Estimated Cost:</span>
                    <strong className="text-lg text-blue-600 font-mono tabular-nums">₹{singleResult.estimated_investment_lakhs}L</strong>
                  </div>
                </div>
              </div>
            ) : (
              <div className="py-20 text-center text-xs text-slate-500">
                Adjust intervention targets and click 'Run Village ML Simulation'.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Mode 3: District Policy Package */}
      {activeTab === 'policy' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
            <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider">Mission Parameters</h3>
            <div className="space-y-1.5">
              <label className="text-xs text-slate-600 block font-medium">Flagship Government Scheme:</label>
              <select
                value={policyType}
                onChange={(e) => setPolicyType(e.target.value)}
                className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-800 px-3 py-2.5 outline-none focus:border-blue-500 shadow-sm"
              >
                <option value="jal_jeevan_mission">Jal Jeevan Mission (100% Piped Tap Water)</option>
                <option value="pmgsy_road_connectivity">PMGSY (All-Weather Pucca Road Access)</option>
                <option value="swachh_bharat_mission">Swachh Bharat Grameen (100% Latrine Coverage)</option>
              </select>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs text-slate-600 block font-medium">Target Taluka:</label>
              <select
                value={policyTaluka}
                onChange={(e) => setPolicyTaluka(e.target.value)}
                className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-800 px-3 py-2.5 outline-none focus:border-blue-500 shadow-sm"
              >
                <option value="All">Entire Nagpur Rural District (13 Talukas)</option>
                {talukas.map((t) => (
                  <option key={t.taluka_name} value={t.taluka_name}>{t.taluka_name}</option>
                ))}
              </select>
            </div>

            <button
              onClick={runPolicyMissionSimulation}
              className="w-full py-2.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold flex items-center justify-center gap-2 transition shadow-sm"
            >
              <Sparkles className="w-3.5 h-3.5" />
              Simulate Mission Impact
            </button>
          </div>

          <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            {policyResult ? (
              <div className="space-y-4">
                <h3 className="text-base font-bold text-slate-900">
                  Mission Impact Summary: {policyResult.policy_name}
                </h3>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                    <span className="text-slate-500 block">Villages Benefited:</span>
                    <strong className="text-slate-900 text-base">{policyResult.villages_impacted_count}</strong>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                    <span className="text-slate-500 block">Total Est. Cost:</span>
                    <strong className="text-emerald-700 text-base font-mono tabular-nums">₹{policyResult.total_estimated_cost_crores} Cr</strong>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                    <span className="text-slate-500 block">Avg Score Before:</span>
                    <strong className="text-rose-600 text-base font-mono tabular-nums">{policyResult.avg_score_before}</strong>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                    <span className="text-slate-500 block">Avg Score After:</span>
                    <strong className="text-emerald-700 text-base font-mono tabular-nums">{policyResult.avg_score_after}</strong>
                  </div>
                </div>
              </div>
            ) : (
              <div className="py-20 text-center text-xs text-slate-500">
                Select mission parameters and click 'Simulate Mission Impact'.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
