import React, { useState, useEffect } from 'react';
import {
  Building2,
  Users,
  Droplets,
  Zap,
  GraduationCap,
  HeartPulse,
  Truck,
  ShieldAlert,
  Brain,
  Sparkles,
  ArrowLeft,
  MapPin,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  FileText,
  Search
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
  Cell
} from 'recharts';
import StatCard from '../components/StatCard';
import PriorityBadge from '../components/PriorityBadge';
import LoadingSpinner from '../components/LoadingSpinner';
import ErrorState from '../components/ErrorState';
import { getVillageById, getVillages } from '../services/api';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ec4899', '#8b5cf6'];

export default function VillageDetailPage({
  village: initialVillage,
  villageId: propVillageId,
  onBack,
  onOpenShap,
  onOpenSim
}) {
  const [village, setVillage] = useState(initialVillage || null);
  const [loading, setLoading] = useState(!initialVillage);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('demographics'); // 'demographics', 'amenities', 'deficits'

  // Village Quick Search
  const [villageSearch, setVillageSearch] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    if (initialVillage) {
      setVillage(initialVillage);
    } else if (propVillageId) {
      loadVillage(propVillageId);
    } else {
      loadVillage(1);
    }
  }, [initialVillage, propVillageId]);

  const loadVillage = async (id) => {
    setLoading(true);
    setError(null);
    try {
      const res = await getVillageById(id);
      setVillage(res.data);
    } catch (err) {
      console.error('Failed to load village details:', err);
      setError('Could not retrieve village record from the Census database.');
    } finally {
      setLoading(false);
    }
  };

  const handleSearchVillages = async (query) => {
    setVillageSearch(query);
    if (!query || query.trim().length < 2) {
      setSearchResults([]);
      return;
    }
    setSearching(true);
    try {
      const res = await getVillages({ search: query.trim(), limit: 8 });
      setSearchResults(Array.isArray(res.data) ? res.data : res.data.items || []);
    } catch (err) {
      console.error(err);
    } finally {
      setSearching(false);
    }
  };

  if (loading) {
    return (
      <div className="py-20 flex justify-center">
        <LoadingSpinner message="Fetching comprehensive Census 2011 village indicators..." />
      </div>
    );
  }

  if (error || !village) {
    return (
      <div className="py-12">
        <ErrorState
          title="Village Record Unavailable"
          message={error || 'Selected village not found in the database.'}
          onRetry={() => loadVillage(1)}
        />
      </div>
    );
  }

  const demo = village.demographics || {};
  const amen = village.amenities || {};

  // Demographic Chart Data
  const genderData = [
    { name: 'Male Population', value: demo.male_population || 0, color: '#2563eb' },
    { name: 'Female Population', value: demo.female_population || 0, color: '#ec4899' },
  ];

  const socialData = [
    { name: 'General & OBC', value: Math.max(0, (demo.population_total || 0) - ((demo.sc_population || 0) + (demo.st_population || 0))), color: '#16a34a' },
    { name: 'Scheduled Caste (SC)', value: demo.sc_population || 0, color: '#f59e0b' },
    { name: 'Scheduled Tribe (ST)', value: demo.st_population || 0, color: '#8b5cf6' },
  ];

  // Sector Score Deficits
  const sectorDeficits = [
    { sector: 'Drinking Water', score: amen.drinking_water ? (amen.tap_water_treated ? 88 : 65) : 15, target: 100 },
    { sector: 'Education', score: (amen.primary_schools_count ? 40 : 0) + (amen.middle_schools_count ? 30 : 0) + (amen.secondary_schools_count ? 20 : 0) + (amen.senior_secondary_schools_count ? 10 : 0), target: 100 },
    { sector: 'Healthcare', score: (amen.primary_health_centres ? 50 : 0) + (amen.primary_health_sub_centres ? 30 : 0) + (amen.dispensaries ? 20 : 0), target: 100 },
    { sector: 'Power Supply', score: Math.round(((amen.electricity_domestic_hours || 0) / 24) * 100), target: 100 },
    { sector: 'Sanitation', score: amen.drainage_closed ? 90 : (amen.drainage_open ? 45 : 10), target: 100 },
    { sector: 'Roads & Transit', score: amen.pucca_road ? 85 : 30, target: 100 },
  ];

  return (
    <div className="space-y-6">
      {/* Top Breadcrumb & Selector Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white border border-slate-200 rounded-xl p-4 shadow-sm">
        <div className="flex items-center gap-3">
          {onBack && (
            <button
              onClick={onBack}
              className="p-2 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-600 hover:text-slate-900 transition"
              title="Return to village directory"
            >
              <ArrowLeft className="w-4 h-4" />
            </button>
          )}
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-blue-600 uppercase tracking-wider">
                Nagpur District • {village.sub_district || village.taluka_name} Taluka
              </span>
              <span className="text-[10px] px-2 py-0.5 rounded bg-slate-100 text-slate-600 border border-slate-200 font-mono">
                Code: #{village.village_code}
              </span>
            </div>
            <h2 className="text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-3 mt-0.5">
              <span>{village.village_name}</span>
              <PriorityBadge
                priority={village.priority_category || 'Medium'}
                score={village.predicted_priority_score}
              />
            </h2>
          </div>
        </div>

        {/* Quick Switcher Search */}
        <div className="relative w-full sm:w-72">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              type="text"
              value={villageSearch}
              onChange={(e) => handleSearchVillages(e.target.value)}
              placeholder="Switch village by name/code..."
              className="w-full pl-9 pr-3 py-1.5 rounded-lg bg-white border border-slate-200 text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-1 focus:ring-blue-500 shadow-sm"
            />
          </div>
          {searchResults.length > 0 && (
            <div className="absolute top-full left-0 right-0 mt-1 bg-white border border-slate-200 rounded-lg shadow-xl z-30 max-h-56 overflow-y-auto divide-y divide-slate-100 text-xs">
              {searchResults.map((v) => (
                <button
                  key={v.id}
                  onClick={() => {
                    loadVillage(v.id);
                    setSearchResults([]);
                    setVillageSearch('');
                  }}
                  className="w-full text-left px-3 py-2 hover:bg-slate-50 flex items-center justify-between text-slate-700 transition"
                >
                  <div>
                    <span className="font-semibold text-slate-900">{v.village_name}</span>
                    <span className="text-slate-500 text-[11px] ml-1.5">({v.sub_district || v.taluka_name})</span>
                  </div>
                  <span className="text-[10px] text-blue-600 font-mono">#{v.village_code}</span>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Action Strip */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-50 border border-slate-200 rounded-xl p-3.5">
        <div className="flex items-center gap-3 text-xs text-slate-600">
          <div className="flex items-center gap-1.5">
            <MapPin className="w-4 h-4 text-emerald-600" />
            <span>
              Geo: {village.latitude?.toFixed(4) || '21.1458'}°N, {village.longitude?.toFixed(4) || '79.0882'}°E
            </span>
          </div>
          <span className="text-slate-300">•</span>
          <div>
            Census Area: <strong className="text-slate-800">{village.area_hectares ? `${village.area_hectares} Ha` : 'N/A'}</strong>
          </div>
          <span className="text-slate-300">•</span>
          <div>
            Status: <strong className={village.is_inhabited ? 'text-emerald-700' : 'text-amber-700'}>
              {village.is_inhabited ? 'Inhabited Rural Village' : 'Uninhabited Village'}
            </strong>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {onOpenShap && (
            <button
              onClick={() => onOpenShap(village)}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shadow-sm transition"
            >
              <Brain className="w-3.5 h-3.5" />
              <span>SHAP Explainability</span>
            </button>
          )}
          {onOpenSim && (
            <button
              onClick={() => onOpenSim(village)}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold shadow-sm transition"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>Simulate Interventions</span>
            </button>
          )}
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-slate-200 space-x-6 text-sm">
        {[
          { id: 'demographics', label: 'Demographics & Population', icon: Users },
          { id: 'amenities', label: 'Amenities & Infrastructure', icon: Droplets },
          { id: 'deficits', label: 'Sector Deficit Scores & Priority', icon: ShieldAlert },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 pb-3 font-medium transition-colors relative ${
                isActive ? 'text-blue-600 border-b-2 border-blue-600 font-semibold' : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* TAB 1: DEMOGRAPHICS */}
      {activeTab === 'demographics' && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <StatCard
              title="Total Population"
              value={(demo.population_total || 0).toLocaleString()}
              subtitle={`${demo.households || 0} Households`}
              icon={Users}
              color="blue"
            />
            <StatCard
              title="Literacy Rate"
              value={`${(demo.literacy_rate || 0).toFixed(1)}%`}
              subtitle={`${demo.literates_total || 0} Literate Residents`}
              icon={GraduationCap}
              color="emerald"
            />
            <StatCard
              title="SC / ST Population"
              value={`${((demo.sc_population || 0) + (demo.st_population || 0)).toLocaleString()}`}
              subtitle={`SC: ${demo.sc_population || 0} | ST: ${demo.st_population || 0}`}
              icon={HeartPulse}
              color="amber"
            />
            <StatCard
              title="Working Workforce"
              value={(demo.total_workers || 0).toLocaleString()}
              subtitle={`${demo.agricultural_workers || 0} Agricultural Labors`}
              icon={Truck}
              color="purple"
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Gender Composition */}
            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
              <h3 className="text-sm font-semibold text-slate-800 mb-4">Gender & Child Distribution</h3>
              <div className="h-64 flex items-center justify-center">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={genderData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      outerRadius={80}
                      label={({ name, percent }) => `${name.split(' ')[0]} (${(percent * 100).toFixed(0)}%)`}
                    >
                      {genderData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', color: '#0f172a', boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)' }}
                      formatter={(val) => [val.toLocaleString(), 'Count']}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-2 text-center text-xs text-slate-500">
                Child Population (0–6 Years): <strong className="text-slate-800">{demo.child_population_0_6 || 0}</strong>
              </div>
            </div>

            {/* Social Group Composition */}
            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
              <h3 className="text-sm font-semibold text-slate-800 mb-4">Social Category Representation</h3>
              <div className="h-64 flex items-center justify-center">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={socialData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={50}
                      outerRadius={80}
                      paddingAngle={4}
                      label={({ name, percent }) => `${name.split(' ')[0]} (${(percent * 100).toFixed(0)}%)`}
                    >
                      {socialData.map((entry, index) => (
                        <Cell key={`cell-social-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', color: '#0f172a', boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)' }}
                      formatter={(val) => [val.toLocaleString(), 'Residents']}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-2 text-center text-xs text-slate-500">
                SC/ST Combined Ratio: <strong className="text-slate-800">
                  {demo.population_total ? `${(((demo.sc_population || 0) + (demo.st_population || 0)) / demo.population_total * 100).toFixed(1)}%` : '0%'}
                </strong>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: AMENITIES & INFRASTRUCTURE */}
      {activeTab === 'amenities' && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {/* Drinking Water */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 shadow-sm">
            <div className="flex items-center gap-2.5 text-blue-600 border-b border-slate-100 pb-2">
              <Droplets className="w-5 h-5" />
              <h4 className="font-semibold text-slate-800 text-sm">Drinking Water Infrastructure</h4>
            </div>
            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between py-1 border-b border-slate-50">
                <span className="text-slate-500">Treated Tap Water</span>
                <span className={amen.tap_water_treated ? 'text-emerald-600 font-semibold' : 'text-rose-600 font-semibold'}>
                  {amen.tap_water_treated ? 'Available' : 'Unavailable'}
                </span>
              </div>
              <div className="flex items-center justify-between py-1 border-b border-slate-50">
                <span className="text-slate-500">Hand Pump Available</span>
                <span className={amen.hand_pump ? 'text-emerald-600 font-semibold' : 'text-slate-500'}>
                  {amen.hand_pump ? 'Yes' : 'No'}
                </span>
              </div>
              <div className="flex items-center justify-between py-1 border-b border-slate-50">
                <span className="text-slate-500">Covered Well Facility</span>
                <span className={amen.covered_well ? 'text-emerald-600 font-semibold' : 'text-slate-500'}>
                  {amen.covered_well ? 'Yes' : 'No'}
                </span>
              </div>
              <div className="flex items-center justify-between py-1">
                <span className="text-slate-500">Tube Well / Borewell</span>
                <span className={amen.tube_well ? 'text-emerald-600 font-semibold' : 'text-slate-500'}>
                  {amen.tube_well ? 'Yes' : 'No'}
                </span>
              </div>
            </div>
          </div>

          {/* Education Facilities */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 shadow-sm">
            <div className="flex items-center gap-2.5 text-emerald-600 border-b border-slate-100 pb-2">
              <GraduationCap className="w-5 h-5" />
              <h4 className="font-semibold text-slate-800 text-sm">Education Facilities</h4>
            </div>
            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between py-1 border-b border-slate-50">
                <span className="text-slate-500">Primary Schools</span>
                <span className="font-semibold text-slate-800">{amen.primary_schools_count || 0} in village</span>
              </div>
              <div className="flex items-center justify-between py-1 border-b border-slate-50">
                <span className="text-slate-500">Middle Schools</span>
                <span className="font-semibold text-slate-800">{amen.middle_schools_count || 0} in village</span>
              </div>
              <div className="flex items-center justify-between py-1 border-b border-slate-50">
                <span className="text-slate-500">Secondary / High Schools</span>
                <span className="font-semibold text-slate-800">{amen.secondary_schools_count || 0} in village</span>
              </div>
              <div className="flex items-center justify-between py-1">
                <span className="text-slate-500">Senior Secondary / Colleges</span>
                <span className="font-semibold text-slate-800">{(amen.senior_secondary_schools_count || 0) + (amen.colleges_count || 0)}</span>
              </div>
            </div>
          </div>

          {/* Healthcare Facilities */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 shadow-sm">
            <div className="flex items-center gap-2.5 text-rose-600 border-b border-slate-100 pb-2">
              <HeartPulse className="w-5 h-5" />
              <h4 className="font-semibold text-slate-800 text-sm">Healthcare Facilities</h4>
            </div>
            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between py-1 border-b border-slate-50">
                <span className="text-slate-500">Primary Health Centre (PHC)</span>
                <span className={amen.primary_health_centres ? 'text-emerald-600 font-semibold' : 'text-slate-500'}>
                  {amen.primary_health_centres ? `${amen.primary_health_centres} Active` : 'None in village'}
                </span>
              </div>
              <div className="flex items-center justify-between py-1 border-b border-slate-50">
                <span className="text-slate-500">Primary Health Sub-centre</span>
                <span className={amen.primary_health_sub_centres ? 'text-emerald-600 font-semibold' : 'text-rose-600 font-semibold'}>
                  {amen.primary_health_sub_centres ? 'Available' : 'Deficit'}
                </span>
              </div>
              <div className="flex items-center justify-between py-1 border-b border-slate-50">
                <span className="text-slate-500">Community Health Centre</span>
                <span className="font-semibold text-slate-800">{amen.community_health_centres || 0}</span>
              </div>
              <div className="flex items-center justify-between py-1">
                <span className="text-slate-500">Dispensary / Hospital</span>
                <span className="font-semibold text-slate-800">{(amen.dispensaries || 0) + (amen.hospitals || 0)}</span>
              </div>
            </div>
          </div>

          {/* Electricity & Energy */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 shadow-sm">
            <div className="flex items-center gap-2.5 text-amber-600 border-b border-slate-100 pb-2">
              <Zap className="w-5 h-5" />
              <h4 className="font-semibold text-slate-800 text-sm">Power & Energy Supply</h4>
            </div>
            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between py-1 border-b border-slate-50">
                <span className="text-slate-500">Domestic Supply (Hours/Day)</span>
                <span className="font-semibold text-amber-600">{amen.electricity_domestic_hours || 0} hrs/day</span>
              </div>
              <div className="flex items-center justify-between py-1 border-b border-slate-50">
                <span className="text-slate-500">Agricultural Feeder Supply</span>
                <span className={amen.electricity_agricultural ? 'text-emerald-600 font-semibold' : 'text-slate-500'}>
                  {amen.electricity_agricultural ? 'Connected' : 'Not Connected'}
                </span>
              </div>
              <div className="flex items-center justify-between py-1">
                <span className="text-slate-500">Overall Electrification</span>
                <span className={amen.electricity ? 'text-emerald-600 font-semibold' : 'text-rose-600 font-semibold'}>
                  {amen.electricity ? 'Electrified' : 'Non-electrified'}
                </span>
              </div>
            </div>
          </div>

          {/* Roads & Transport */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 shadow-sm">
            <div className="flex items-center gap-2.5 text-cyan-600 border-b border-slate-100 pb-2">
              <Truck className="w-5 h-5" />
              <h4 className="font-semibold text-slate-800 text-sm">Roads & Connectivity</h4>
            </div>
            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between py-1 border-b border-slate-50">
                <span className="text-slate-500">All-Weather Pucca Road</span>
                <span className={amen.pucca_road ? 'text-emerald-600 font-semibold' : 'text-rose-600 font-semibold'}>
                  {amen.pucca_road ? 'Connected' : 'Kutcha Road Only'}
                </span>
              </div>
              <div className="flex items-center justify-between py-1 border-b border-slate-50">
                <span className="text-slate-500">Public Bus Service (MSRTC)</span>
                <span className={amen.public_bus_service ? 'text-emerald-600 font-semibold' : 'text-slate-500'}>
                  {amen.public_bus_service ? 'Available' : 'No regular bus'}
                </span>
              </div>
              <div className="flex items-center justify-between py-1">
                <span className="text-slate-500">Banking / Post Office</span>
                <span className="font-semibold text-slate-800">
                  {amen.banking_facility ? 'Bank branch' : amen.post_office ? 'Post office' : 'None in village'}
                </span>
              </div>
            </div>
          </div>

          {/* Sanitation & Drainage */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 shadow-sm">
            <div className="flex items-center gap-2.5 text-purple-600 border-b border-slate-100 pb-2">
              <ShieldAlert className="w-5 h-5" />
              <h4 className="font-semibold text-slate-800 text-sm">Sanitation & Drainage</h4>
            </div>
            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between py-1 border-b border-slate-50">
                <span className="text-slate-500">Closed Underground Drainage</span>
                <span className={amen.drainage_closed ? 'text-emerald-600 font-semibold' : 'text-rose-600 font-semibold'}>
                  {amen.drainage_closed ? 'Installed' : 'Deficit'}
                </span>
              </div>
              <div className="flex items-center justify-between py-1 border-b border-slate-50">
                <span className="text-slate-500">Open Surface Drainage</span>
                <span className={amen.drainage_open ? 'text-amber-600 font-semibold' : 'text-slate-500'}>
                  {amen.drainage_open ? 'Present' : 'None'}
                </span>
              </div>
              <div className="flex items-center justify-between py-1">
                <span className="text-slate-500">Community Toilet Complex</span>
                <span className={amen.community_toilet ? 'text-emerald-600 font-semibold' : 'text-slate-500'}>
                  {amen.community_toilet ? 'Available' : 'None'}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: SECTOR DEFICITS & PRIORITY */}
      {activeTab === 'deficits' && (
        <div className="space-y-6">
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-base font-semibold text-slate-900">Sector Infrastructure Adequacy vs Target</h3>
                <p className="text-xs text-slate-500">
                  Scores calculated from Census 2011 amenity availability. Scores below 50 indicate critical intervention needs.
                </p>
              </div>
              <div className="text-right">
                <div className="text-2xl font-bold text-amber-600">{village.predicted_priority_score} / 100</div>
                <div className="text-[10px] text-slate-500">XGBoost Deficit Priority Score</div>
              </div>
            </div>

            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={sectorDeficits} layout="vertical" margin={{ top: 10, right: 30, left: 80, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                  <XAxis type="number" domain={[0, 100]} stroke="#64748b" />
                  <YAxis dataKey="sector" type="category" stroke="#64748b" width={100} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', color: '#0f172a', boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)' }}
                    formatter={(val) => [`${val}%`, 'Adequacy Score']}
                  />
                  <Bar dataKey="score" radius={[0, 4, 4, 0]}>
                    {sectorDeficits.map((entry, index) => (
                      <Cell
                        key={`cell-${index}`}
                        fill={entry.score < 40 ? '#dc2626' : entry.score < 70 ? '#f59e0b' : '#16a34a'}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
