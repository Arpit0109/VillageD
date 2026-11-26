import React, { useState, useEffect } from 'react';
import {
  Droplets,
  GraduationCap,
  HeartPulse,
  Zap,
  Truck,
  ShieldAlert,
  Filter,
  RefreshCw,
  AlertTriangle,
  CheckCircle,
  XCircle,
  HelpCircle
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
  Cell
} from 'recharts';
import StatCard from '../components/StatCard';
import ChartCard from '../components/ChartCard';
import DataTable from '../components/DataTable';
import LoadingSpinner from '../components/LoadingSpinner';
import FilterPanel, { NAGPUR_TALUKAS } from '../components/FilterPanel';
import { getVillages, getVillageSummary } from '../services/api';

const SECTOR_METRICS = [
  { name: 'Treated Tap Water', coverage: 28.4, target: 100, sector: 'Water', icon: Droplets, color: '#3b82f6' },
  { name: 'Hand Pump / Wells', coverage: 84.1, target: 100, sector: 'Water', icon: Droplets, color: '#60a5fa' },
  { name: 'Primary Schools', coverage: 88.6, target: 100, sector: 'Education', icon: GraduationCap, color: '#10b981' },
  { name: 'Middle / High School', coverage: 34.2, target: 80, sector: 'Education', icon: GraduationCap, color: '#34d399' },
  { name: 'Health Sub-centres', coverage: 26.8, target: 70, sector: 'Healthcare', icon: HeartPulse, color: '#ef4444' },
  { name: 'Primary Health Centres', coverage: 7.2, target: 20, sector: 'Healthcare', icon: HeartPulse, color: '#f87171' },
  { name: 'Domestic Power (≥18h)', coverage: 78.5, target: 100, sector: 'Electricity', icon: Zap, color: '#f59e0b' },
  { name: 'Pucca All-Weather Road', coverage: 76.4, target: 100, sector: 'Roads', icon: Truck, color: '#06b6d4' },
  { name: 'Public Bus Connectivity', coverage: 52.8, target: 90, sector: 'Roads', icon: Truck, color: '#22d3ee' },
  { name: 'Closed Underground Drain', coverage: 12.6, target: 60, sector: 'Sanitation', icon: ShieldAlert, color: '#8b5cf6' },
];

export default function AmenitiesPage() {
  const [selectedTaluka, setSelectedTaluka] = useState('All');
  const [selectedSector, setSelectedSector] = useState('All');
  const [villages, setVillages] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDeficitVillages();
  }, [selectedTaluka]);

  const fetchDeficitVillages = async () => {
    setLoading(true);
    try {
      const res = await getVillages({
        taluka: selectedTaluka,
        limit: 50,
      });
      const data = Array.isArray(res.data) ? res.data : res.data.items || [];
      setVillages(data);
    } catch (err) {
      console.error('Failed to load amenity deficit villages:', err);
    } finally {
      setLoading(false);
    }
  };

  const filteredMetrics = selectedSector === 'All'
    ? SECTOR_METRICS
    : SECTOR_METRICS.filter((m) => m.sector.toLowerCase().includes(selectedSector.toLowerCase()));

  const columns = [
    { key: 'village_code', label: 'Census Code', width: 'w-24', render: (v) => <span className="font-mono text-blue-600 font-medium">#{v.village_code}</span> },
    { key: 'village_name', label: 'Village Name', sortable: true, render: (v) => <strong className="text-slate-800 font-semibold">{v.village_name}</strong> },
    { key: 'sub_district', label: 'Taluka', render: (v) => v.sub_district || v.taluka_name },
    {
      key: 'water_status',
      label: 'Drinking Water',
      render: (v) => {
        const hasTreated = v.amenities?.tap_water_treated;
        const hasWater = v.amenities?.drinking_water;
        return (
          <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
            hasTreated ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' :
            hasWater ? 'bg-amber-50 text-amber-700 border border-amber-200' :
            'bg-rose-50 text-rose-700 border border-rose-200'
          }`}>
            {hasTreated ? 'Treated Tap' : hasWater ? 'Well/Pump' : 'Deficit'}
          </span>
        );
      }
    },
    {
      key: 'schools',
      label: 'Schools',
      render: (v) => `${v.amenities?.primary_schools_count || 0} Prim / ${v.amenities?.middle_schools_count || 0} Mid`
    },
    {
      key: 'health',
      label: 'Health Access',
      render: (v) => {
        const phc = v.amenities?.primary_health_centres;
        const sub = v.amenities?.primary_health_sub_centres;
        return (
          <span className={phc || sub ? 'text-emerald-600 font-medium' : 'text-rose-600'}>
            {phc ? 'PHC' : sub ? 'Sub-centre' : 'No facility'}
          </span>
        );
      }
    },
    {
      key: 'power',
      label: 'Power Supply',
      render: (v) => `${v.amenities?.electricity_domestic_hours || 0} hrs/day`
    },
    {
      key: 'drainage',
      label: 'Drainage',
      render: (v) => (
        <span className={v.amenities?.drainage_closed ? 'text-emerald-600 font-medium' : v.amenities?.drainage_open ? 'text-amber-600 font-medium' : 'text-rose-600'}>
          {v.amenities?.drainage_closed ? 'Closed' : v.amenities?.drainage_open ? 'Open' : 'None'}
        </span>
      )
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 tracking-tight">
            Village Amenities & Infrastructure Directory
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Census 2011 Verified Amenities • Sector Adequacy across Drinking Water, Education, Health, Power, and Sanitation
          </p>
        </div>

        <button
          onClick={fetchDeficitVillages}
          className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-white hover:bg-slate-50 border border-slate-200 text-xs text-slate-700 shadow-sm transition self-start sm:self-auto"
        >
          <RefreshCw className="w-3.5 h-3.5 text-slate-500" />
          <span>Refresh Data</span>
        </button>
      </div>

      {/* Sector Quick Stats */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        <StatCard
          title="Treated Water"
          value="28.4%"
          subtitle="528 Villages"
          icon={Droplets}
          color="blue"
        />
        <StatCard
          title="Primary Schools"
          value="88.6%"
          subtitle="1,647 Villages"
          icon={GraduationCap}
          color="emerald"
        />
        <StatCard
          title="Health Sub-centres"
          value="26.8%"
          subtitle="498 Villages"
          icon={HeartPulse}
          color="red"
        />
        <StatCard
          title="Avg Power"
          value="18.6 hrs"
          subtitle="Daily domestic"
          icon={Zap}
          color="amber"
        />
        <StatCard
          title="Pucca Roads"
          value="76.4%"
          subtitle="1,420 Villages"
          icon={Truck}
          color="blue"
        />
        <StatCard
          title="Closed Drainage"
          value="12.6%"
          subtitle="Critical Deficit"
          icon={ShieldAlert}
          color="purple"
        />
      </div>

      {/* Amenity Coverage Penetration Chart */}
      <ChartCard
        title="Infrastructure Coverage & Gap Analysis"
        subtitle="Percentage of Nagpur rural villages equipped with fundamental public amenities"
        badge="Official Census Benchmark"
        badgeColor="emerald"
      >
        <div className="h-80 w-full pt-4">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={filteredMetrics} layout="vertical" margin={{ top: 10, right: 30, left: 140, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
              <XAxis type="number" domain={[0, 100]} stroke="#64748b" tickFormatter={(v) => `${v}%`} />
              <YAxis type="category" dataKey="name" stroke="#64748b" width={130} fontSize={11} />
              <Tooltip
                contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', color: '#0f172a', boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)' }}
                formatter={(val) => [`${val}%`, 'Coverage Rate']}
              />
              <Bar dataKey="coverage" name="Village Coverage %" radius={[0, 4, 4, 0]}>
                {filteredMetrics.map((entry, index) => (
                  <Cell
                    key={`cell-${index}`}
                    fill={entry.coverage < 30 ? '#dc2626' : entry.coverage < 70 ? '#f59e0b' : '#16a34a'}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>

      {/* Filter and Table */}
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
          <h3 className="text-base font-semibold text-slate-800">
            Village Infrastructure Audit Matrix ({villages.length} Villages Loaded)
          </h3>
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-500">Filter Taluka:</span>
            <select
              value={selectedTaluka}
              onChange={(e) => setSelectedTaluka(e.target.value)}
              className="bg-white border border-slate-200 text-slate-700 text-xs rounded-lg px-2.5 py-1.5 focus:ring-1 focus:ring-blue-500 shadow-sm"
            >
              <option value="All">All 13 Rural Talukas</option>
              {NAGPUR_TALUKAS.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
        </div>

        <DataTable
          columns={columns}
          data={villages}
          loading={loading}
          rowKey="id"
        />
      </div>
    </div>
  );
}
