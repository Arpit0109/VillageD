import React, { useState, useEffect } from 'react';
import {
  FileText,
  FileSpreadsheet,
  Download,
  Printer,
  ShieldCheck,
  Building,
  AlertTriangle,
  RefreshCw,
  Sliders,
  Calendar,
  Layers,
  Sparkles,
  CheckCircle2,
  Users,
  Compass,
  ArrowRight,
  Info,
  Clock,
  ExternalLink,
  Table as TableIcon
} from 'lucide-react';
import {
  getVillages,
  generateReport,
  getReports,
  getDistrictOverviewReport
} from '../services/api';

const SECTORS = ['All', 'Water', 'Roads', 'Healthcare', 'Education', 'Sanitation', 'Electricity'];
const TIME_PERIODS = ['FY 2024-25 (Annual Plan)', 'FY 2025-26 (Projected)', 'Q3 2024 (Quarterly Review)', '15th Finance Commission Cycle'];
const BUDGET_SCENARIOS = ['₹50 Lakh Baseline', '₹30 Lakh Conservative', '₹75 Lakh Accelerated', '₹1 Crore Saturation'];

export default function ReportsPage({ selectedVillage }) {
  const [villages, setVillages] = useState([]);
  const [selectedVillageId, setSelectedVillageId] = useState(selectedVillage?.id || 1);
  const [sector, setSector] = useState('All');
  const [timePeriod, setTimePeriod] = useState('FY 2024-25 (Annual Plan)');
  const [budgetScenario, setBudgetScenario] = useState('₹50 Lakh Baseline');

  const [currentReport, setCurrentReport] = useState(null);
  const [reportHistory, setReportHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);

  useEffect(() => {
    fetchVillagesList();
    fetchReportHistory();
  }, []);

  useEffect(() => {
    handleGenerateReport();
  }, [selectedVillageId]);

  const fetchVillagesList = async () => {
    try {
      const res = await getVillages({ limit: 100 });
      setVillages(res.data || []);
      if (!selectedVillage && res.data?.length > 0) {
        setSelectedVillageId(res.data[0].id);
      }
    } catch (err) {
      console.error('Failed to load villages list:', err);
    }
  };

  const fetchReportHistory = async () => {
    setHistoryLoading(true);
    try {
      const res = await getReports({ limit: 20 });
      setReportHistory(res.data || []);
    } catch (err) {
      console.error('Failed to load report history:', err);
    } finally {
      setHistoryLoading(false);
    }
  };

  const handleGenerateReport = async () => {
    setLoading(true);
    try {
      const payload = {
        village_id: parseInt(selectedVillageId, 10),
        sector: sector,
        time_period: timePeriod,
        budget_scenario: budgetScenario,
        include_shap: true,
        include_gis: true,
        include_scenario_comparison: true,
        format: 'json',
      };
      const res = await generateReport(payload);
      setCurrentReport(res.data);
      fetchReportHistory();
    } catch (err) {
      console.error('Failed to generate report:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="p-2 rounded-lg bg-blue-50 border border-blue-200 text-blue-600">
              <FileText className="w-5 h-5" />
            </span>
            <div>
              <h1 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
                Government Development Planning & Analytics Reports
              </h1>
              <p className="text-xs text-slate-500">
                Official Zilla Parishad & DPC Assessment • Verified Census 2011 Data, AI Priority, SHAP & OR-Tools MIP
              </p>
            </div>
          </div>
        </div>

        {currentReport?.report_id && (
          <div className="flex items-center gap-2">
            <a
              href={`/api/reports/${currentReport.report_id}/pdf`}
              download
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-rose-600 hover:bg-rose-700 text-xs font-semibold text-white shadow-sm transition"
            >
              <Download className="w-3.5 h-3.5" />
              Download PDF Report
            </a>
            <a
              href={`/api/reports/${currentReport.report_id}/excel`}
              download
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-xs font-semibold text-white shadow-sm transition"
            >
              <FileSpreadsheet className="w-3.5 h-3.5" />
              Download Excel Workbook
            </a>
          </div>
        )}
      </div>

      {/* Control & Selection Panel */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <Sliders className="w-4 h-4 text-blue-600" />
            <h3 className="text-sm font-semibold text-slate-900">Report Parameters Configuration</h3>
          </div>
          {loading && (
            <div className="flex items-center gap-2 text-xs text-blue-600 font-medium">
              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
              <span>Synthesizing Live Models & Compiling Report...</span>
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Village Selector */}
          <div className="space-y-1.5">
            <label className="text-xs text-slate-600 block font-medium">Target Rural Village:</label>
            <select
              value={selectedVillageId}
              onChange={(e) => setSelectedVillageId(parseInt(e.target.value, 10))}
              className="w-full bg-white border border-slate-200 rounded-lg text-xs text-slate-800 px-3 py-2.5 focus:outline-none focus:border-blue-500 shadow-sm"
            >
              {villages.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.village_name} ({v.taluka_name}) - Priority: {v.predicted_priority_score}
                </option>
              ))}
            </select>
          </div>

          {/* Development Sector */}
          <div className="space-y-1.5">
            <label className="text-xs text-slate-600 block font-medium">Focus Development Sector:</label>
            <select
              value={sector}
              onChange={(e) => setSector(e.target.value)}
              className="w-full bg-white border border-slate-200 rounded-lg text-xs text-slate-800 px-3 py-2.5 focus:outline-none focus:border-blue-500 shadow-sm"
            >
              {SECTORS.map((s) => (
                <option key={s} value={s}>{s === 'All' ? 'All Sectors (Comprehensive)' : `${s} Sector`}</option>
              ))}
            </select>
          </div>

          {/* Time Period */}
          <div className="space-y-1.5">
            <label className="text-xs text-slate-600 block font-medium">Planning Cycle / Time Period:</label>
            <select
              value={timePeriod}
              onChange={(e) => setTimePeriod(e.target.value)}
              className="w-full bg-white border border-slate-200 rounded-lg text-xs text-slate-800 px-3 py-2.5 focus:outline-none focus:border-blue-500 shadow-sm"
            >
              {TIME_PERIODS.map((t) => (
                <option key={t} value={t}>{t}</option>
              ))}
            </select>
          </div>

          {/* Budget Scenario */}
          <div className="space-y-1.5">
            <label className="text-xs text-slate-600 block font-medium">Budget Scenario Allocation:</label>
            <select
              value={budgetScenario}
              onChange={(e) => setBudgetScenario(e.target.value)}
              className="w-full bg-white border border-slate-200 rounded-lg text-xs text-slate-800 px-3 py-2.5 focus:outline-none focus:border-blue-500 shadow-sm"
            >
              {BUDGET_SCENARIOS.map((b) => (
                <option key={b} value={b}>{b}</option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex justify-end pt-2 border-t border-slate-100">
          <button
            onClick={handleGenerateReport}
            disabled={loading}
            className="px-5 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-semibold flex items-center gap-2 transition shadow-sm"
          >
            <Sparkles className="w-3.5 h-3.5" />
            Generate & Compile Report
          </button>
        </div>
      </div>

      {/* Main Report Document Canvas */}
      {currentReport ? (
        <div className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 shadow-xl space-y-8 text-slate-800">
          {/* Official Document Banner */}
          <div className="border-b border-slate-100 pb-6 text-center space-y-2">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-50 text-blue-700 border border-blue-200 text-xs font-semibold uppercase tracking-wider">
              <ShieldCheck className="w-3.5 h-3.5" />
              Official Government Decision-Support Assessment • Nagpur District
            </div>
            <h2 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-wide">
              {currentReport.report_title}
            </h2>
            <div className="flex flex-wrap justify-center items-center gap-4 text-xs text-slate-500 pt-1 font-mono">
              <span>Report Generated: {currentReport.generation_date}</span>
              <span>•</span>
              <span>Census Baseline: Year {currentReport.census_data_year}</span>
              <span>•</span>
              <span className="text-emerald-700 font-semibold">Rural Boundary Verified</span>
            </div>
          </div>

          {/* 1. Village Profile & 2. Population Details */}
          <div className="space-y-3">
            <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2 border-b border-slate-100 pb-2">
              <Building className="w-4 h-4 text-blue-600" />
              1. Village Profile & Demographic Baseline
            </h3>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block text-[10px]">Village Code:</span>
                <strong className="text-slate-900 font-mono text-sm">#{currentReport.village_profile.village_code}</strong>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block text-[10px]">Taluka (Sub-District):</span>
                <strong className="text-slate-900 text-sm">{currentReport.village_profile.taluka_name}</strong>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block text-[10px]">Total Population:</span>
                <strong className="text-blue-700 font-mono text-sm">{currentReport.population_details.total_population.toLocaleString()}</strong>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block text-[10px]">Households Count:</span>
                <strong className="text-slate-900 font-mono text-sm">{currentReport.population_details.households_count.toLocaleString()}</strong>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block text-[10px]">Sex Ratio:</span>
                <strong className="text-slate-900 font-mono text-sm">{currentReport.population_details.sex_ratio_per_1000_males} F / 1000 M</strong>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block text-[10px]">Literacy Rate:</span>
                <strong className="text-emerald-700 font-mono text-sm">{currentReport.population_details.literacy_rate_pct}%</strong>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block text-[10px]">Literate Citizens:</span>
                <strong className="text-slate-900 font-mono text-sm">{currentReport.population_details.total_literate_population.toLocaleString()}</strong>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block text-[10px]">Sub-District HQ Distance:</span>
                <strong className="text-slate-900 font-mono text-sm">{currentReport.village_profile.distance_to_subdistrict_hq_km} km</strong>
              </div>
            </div>
          </div>

          {/* 3. Amenities Status */}
          <div className="space-y-3">
            <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2 border-b border-slate-100 pb-2">
              <Layers className="w-4 h-4 text-emerald-600" />
              2. Village Amenities & Infrastructure Audit
            </h3>

            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 text-xs">
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block text-[10px]">Tap Water Coverage:</span>
                <strong className="text-blue-700 font-mono text-sm">{currentReport.amenities_status.tap_water_coverage_pct}%</strong>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block text-[10px]">Pucca Road Access:</span>
                <strong className={currentReport.amenities_status.pucca_road_access ? 'text-emerald-700' : 'text-rose-700'}>
                  {currentReport.amenities_status.pucca_road_access ? 'Yes (Connected)' : 'No (Deficit)'}
                </strong>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block text-[10px]">Domestic Power:</span>
                <strong className="text-amber-700 font-mono text-sm">{currentReport.amenities_status.electricity_domestic_hrs} hrs/day</strong>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block text-[10px]">Latrine Coverage:</span>
                <strong className="text-purple-700 font-mono text-sm">{currentReport.amenities_status.latrine_coverage_pct}%</strong>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block text-[10px]">Distance to PHC:</span>
                <strong className="text-rose-700 font-mono text-sm">{currentReport.amenities_status.distance_to_phc_km} km</strong>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block text-[10px]">Drainage System:</span>
                <strong className="text-slate-900 text-xs">{currentReport.amenities_status.drainage_system}</strong>
              </div>
            </div>
          </div>

          {/* 4. Complaint Summary & 7. GIS Hotspot Summary */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Citizen Complaints */}
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
              <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider flex items-center justify-between">
                <span>Citizen Grievance Redressal Audit</span>
                <span className="font-mono text-amber-700 font-semibold">{currentReport.complaint_summary.total_grievances_recorded} Records</span>
              </h4>
              <div className="flex items-center gap-3 text-xs">
                <div className="px-2.5 py-1 rounded bg-white border border-slate-200 shadow-sm">
                  <span className="text-slate-500 text-[10px]">Urgent / Critical:</span>{' '}
                  <strong className="text-rose-700">{currentReport.complaint_summary.urgent_open_grievances}</strong>
                </div>
                <div className="px-2.5 py-1 rounded bg-white border border-slate-200 shadow-sm">
                  <span className="text-slate-500 text-[10px]">Top Category:</span>{' '}
                  <strong className="text-blue-700">
                    {Object.keys(currentReport.complaint_summary.category_distribution)[0] || 'Water'}
                  </strong>
                </div>
              </div>
              <div className="space-y-1.5 pt-1">
                {currentReport.complaint_summary.recent_grievances?.map((g, idx) => (
                  <div key={idx} className="p-2 rounded bg-white border border-slate-200 text-[11px] space-y-0.5 shadow-sm">
                    <div className="flex justify-between items-center text-[10px]">
                      <span className="font-mono text-blue-700 font-semibold">{g.complaint_code}</span>
                      <span className="text-rose-700 font-semibold">{g.priority}</span>
                    </div>
                    <p className="text-slate-700 italic">"{g.excerpt}"</p>
                  </div>
                ))}
              </div>
            </div>

            {/* GIS Hotspot Corridor */}
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
              <h4 className="text-xs font-bold text-slate-900 uppercase tracking-wider flex items-center justify-between">
                <span>GIS & DBSCAN Spatial Corridor Summary</span>
                <Compass className="w-4 h-4 text-emerald-600" />
              </h4>
              <div className="text-xs space-y-1.5">
                <div>
                  <span className="text-slate-500 text-[10px] block">Validated Geographic Coordinates:</span>
                  <strong className="text-slate-900 font-mono">
                    {currentReport.gis_hotspot_summary.coordinates.latitude}° N, {currentReport.gis_hotspot_summary.coordinates.longitude}° E
                  </strong>
                </div>
                <div>
                  <span className="text-slate-500 text-[10px] block">Spatial Corridor Status:</span>
                  <p className="text-slate-700 font-medium">
                    {currentReport.gis_hotspot_summary.cluster_info}
                  </p>
                </div>
                <div className="pt-2 border-t border-slate-200">
                  <span className="text-slate-500 text-[10px] block">Spatial Procurement Directive:</span>
                  <p className="text-xs text-emerald-700 font-medium">
                    {currentReport.gis_hotspot_summary.recommended_spatial_action}
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* 5. AI Priority Predictions & 6. SHAP Explanations */}
          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-200 pb-2">
              <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-blue-600" />
                3. XGBoost AI Priority Prediction & SHAP Feature Attributions
              </h3>
              <div className="flex items-center gap-2 font-mono text-xs">
                <span className="text-slate-500">Score:</span>
                <span className="text-lg font-bold text-rose-700">
                  {currentReport.ai_priority_predictions.overall_priority_score} / 100
                </span>
                <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-50 text-rose-700 border border-rose-200">
                  {currentReport.ai_priority_predictions.priority_category}
                </span>
              </div>
            </div>

            <div className="p-3 rounded-lg bg-white border border-slate-200 text-xs leading-relaxed text-slate-700 shadow-sm">
              <strong className="text-slate-900 block mb-1">Executive SHAP Narrative Explanation:</strong>
              {currentReport.shap_explanations.narrative_explanation}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div>
                <span className="text-[11px] font-semibold text-rose-700 block mb-1.5 uppercase">
                  Top Deprivation Factors (Pushing Priority Higher):
                </span>
                <div className="space-y-1">
                  {currentReport.shap_explanations.positive_drivers_of_deprivation?.map((d, idx) => (
                    <div key={idx} className="flex justify-between p-1.5 rounded bg-white border border-slate-200 shadow-sm">
                      <span className="text-slate-700">{d.feature_name || d.feature}</span>
                      <strong className="text-rose-700 font-mono">+{d.shap_value}</strong>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <span className="text-[11px] font-semibold text-emerald-700 block mb-1.5 uppercase">
                  Protective Factors (Reducing Priority Deficit):
                </span>
                <div className="space-y-1">
                  {currentReport.shap_explanations.protective_factors?.map((d, idx) => (
                    <div key={idx} className="flex justify-between p-1.5 rounded bg-white border border-slate-200 shadow-sm">
                      <span className="text-slate-700">{d.feature_name || d.feature}</span>
                      <strong className="text-emerald-700 font-mono">{d.shap_value}</strong>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* 8. Recommended Projects, 9. Budget Allocation & 10. Expected Beneficiaries */}
          <div className="space-y-3">
            <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center justify-between border-b border-slate-100 pb-2">
              <span className="flex items-center gap-2">
                <TableIcon className="w-4 h-4 text-blue-600" />
                4. Recommended Development Projects & Allocation ({currentReport.budget_allocation.selected_scenario})
              </span>
              <span className="text-xs font-mono text-emerald-700 font-bold">
                Allocated: ₹{currentReport.budget_allocation.allocated_expenditure_lakhs}L of ₹{currentReport.budget_allocation.budget_ceiling_lakhs}L
              </span>
            </h3>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead className="bg-slate-50 text-slate-600 text-[10px] uppercase tracking-wider">
                  <tr>
                    <th className="p-2.5 border-b border-slate-200">Project Intervention</th>
                    <th className="p-2.5 border-b border-slate-200">Sector</th>
                    <th className="p-2.5 border-b border-slate-200">Cost (₹L)</th>
                    <th className="p-2.5 border-b border-slate-200">Beneficiaries</th>
                    <th className="p-2.5 border-b border-slate-200">BCR</th>
                    <th className="p-2.5 border-b border-slate-200 text-center">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-sans">
                  {currentReport.recommended_development_projects?.map((p, idx) => {
                    const isSanctioned = currentReport.budget_allocation.sanctioned_projects?.some(
                      (sp) => sp.project_name === p.project_name
                    );
                    return (
                      <tr key={idx} className="hover:bg-slate-50">
                        <td className="p-2.5 font-medium text-slate-900">{p.project_name}</td>
                        <td className="p-2.5 font-mono text-blue-700">{p.sector}</td>
                        <td className="p-2.5 font-mono">₹{p.estimated_cost_lakhs}L</td>
                        <td className="p-2.5 font-mono text-emerald-700">{p.estimated_beneficiaries.toLocaleString()}</td>
                        <td className="p-2.5 font-mono">{p.benefit_cost_ratio}</td>
                        <td className="p-2.5 text-center">
                          {isSanctioned ? (
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
                              Sanctioned
                            </span>
                          ) : (
                            <span className="text-[10px] text-slate-500">Buffer Pending</span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* 11. Scenario Comparison */}
          <div className="space-y-3">
            <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider border-b border-slate-100 pb-2">
              5. Multi-Budget What-If Scenario Matrix
            </h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {Object.entries(currentReport.scenario_comparison || {}).map(([sName, sData]) => (
                <div key={sName} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-1.5 shadow-sm">
                  <span className="text-[11px] font-bold text-slate-900 block">{sName}</span>
                  <div className="flex justify-between text-slate-600">
                    <span>Ceiling:</span>
                    <strong className="text-slate-900 font-mono">₹{sData.budget_lakhs}L</strong>
                  </div>
                  <div className="flex justify-between text-slate-600">
                    <span>Expenditure:</span>
                    <strong className="text-emerald-700 font-mono">₹{sData.expenditure_lakhs}L</strong>
                  </div>
                  <div className="flex justify-between text-slate-600">
                    <span>Funded Projects:</span>
                    <strong className="text-blue-700 font-mono">{sData.funded_projects_count}</strong>
                  </div>
                  <div className="flex justify-between text-slate-600">
                    <span>Beneficiaries:</span>
                    <strong className="text-slate-900 font-mono">{sData.beneficiaries.toLocaleString()}</strong>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Important Assumptions & Limitations */}
          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-2">
            <div className="flex items-center gap-2 text-amber-700 font-semibold">
              <AlertTriangle className="w-4 h-4" />
              <span>Statutory Assumptions, Data Source & Limitations</span>
            </div>
            <p className="text-slate-600 text-[11px] leading-relaxed">
              {currentReport.assumptions_and_limitations}
            </p>
            <div className="pt-2 border-t border-slate-200 text-[10px] text-slate-500 flex flex-wrap justify-between gap-2 font-mono">
              <span>Data Source: {currentReport.data_source_information}</span>
              <span>Model: {currentReport.model_versions?.xgboost_priority_model} • {currentReport.model_versions?.ortools_optimization_solver}</span>
            </div>
          </div>
        </div>
      ) : null}

      {/* Generated Reports History Drawer */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-3">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4 text-slate-500" />
            <h3 className="text-sm font-semibold text-slate-900">Generated Reports Audit Archive</h3>
          </div>
          <span className="text-xs text-slate-500 font-mono">{reportHistory.length} reports on file</span>
        </div>

        {reportHistory.length === 0 ? (
          <p className="text-xs text-slate-500 py-4 text-center">No reports generated yet in this session.</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {reportHistory.map((rep) => (
              <div key={rep.report_id} className="py-2.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
                <div>
                  <h4 className="font-semibold text-slate-900">{rep.report_title}</h4>
                  <div className="text-[11px] text-slate-500 flex items-center gap-2 mt-0.5">
                    <span>{rep.sector} Sector</span>
                    <span>•</span>
                    <span>{rep.budget_scenario}</span>
                    <span>•</span>
                    <span className="font-mono">{rep.time_period}</span>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <a
                    href={rep.pdf_url}
                    download
                    className="px-2.5 py-1 rounded bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-[11px] font-semibold flex items-center gap-1 transition"
                  >
                    <Download className="w-3 h-3" />
                    PDF
                  </a>
                  <a
                    href={rep.excel_url}
                    download
                    className="px-2.5 py-1 rounded bg-emerald-50 hover:bg-emerald-100 text-emerald-700 border border-emerald-200 text-[11px] font-semibold flex items-center gap-1 transition"
                  >
                    <FileSpreadsheet className="w-3 h-3" />
                    Excel
                  </a>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
