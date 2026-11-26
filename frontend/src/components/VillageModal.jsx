import React from 'react';
import { X, Droplets, Zap, Shield, HeartPulse, GraduationCap, Building, ExternalLink } from 'lucide-react';
import PriorityBadge from './PriorityBadge';

export default function VillageModal({ village, onClose, onOpenShap, onOpenSim }) {
  if (!village) return null;

  return (
    <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-white border border-slate-200 rounded-2xl w-full max-w-3xl max-h-[90vh] overflow-y-auto shadow-2xl">
        {/* Header */}
        <div className="p-6 border-b border-slate-200 flex items-start justify-between sticky top-0 bg-white/95 backdrop-blur z-10">
          <div>
            <div className="flex items-center gap-3">
              <h2 className="text-xl font-bold text-slate-900">{village.village_name}</h2>
              <PriorityBadge category={village.priority_category} score={village.predicted_priority_score} />
            </div>
            <p className="text-sm text-slate-500 mt-1">
              Taluka: <strong className="text-slate-800">{village.taluka_name}</strong> • Census Code: <span className="font-mono">{village.village_code}</span> • District: Nagpur
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-lg bg-slate-100 text-slate-500 hover:text-slate-800 hover:bg-slate-200 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6">
          {/* Demographics Overview */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <div className="bg-slate-50 p-3 rounded-xl border border-slate-200">
              <p className="text-xs text-slate-500">Total Population</p>
              <p className="text-lg font-bold text-slate-900 mt-1">{village.total_population.toLocaleString()}</p>
              <p className="text-[11px] text-slate-500 mt-0.5">M: {village.male_population} • F: {village.female_population}</p>
            </div>
            <div className="bg-slate-50 p-3 rounded-xl border border-slate-200">
              <p className="text-xs text-slate-500">Total Households</p>
              <p className="text-lg font-bold text-slate-900 mt-1">{village.total_households}</p>
              <p className="text-[11px] text-slate-500 mt-0.5">Avg: {(village.total_population / village.total_households).toFixed(1)}/hh</p>
            </div>
            <div className="bg-slate-50 p-3 rounded-xl border border-slate-200">
              <p className="text-xs text-slate-500">Literacy Rate</p>
              <p className="text-lg font-bold text-emerald-600 mt-1">{village.literacy_rate}%</p>
              <p className="text-[11px] text-slate-500 mt-0.5">Census 2011</p>
            </div>
            <div className="bg-slate-50 p-3 rounded-xl border border-slate-200">
              <p className="text-xs text-slate-500">Agri Workers</p>
              <p className="text-lg font-bold text-amber-600 mt-1">{village.agricultural_workers}</p>
              <p className="text-[11px] text-slate-500 mt-0.5">{((village.agricultural_workers / (village.total_workers || 1)) * 100).toFixed(0)}% of workers</p>
            </div>
          </div>

          {/* Infrastructure Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Water & Sanitation */}
            <div className="bg-slate-50/70 border border-slate-200 rounded-xl p-4 space-y-3">
              <div className="flex items-center gap-2 text-sm font-semibold text-blue-600 border-b border-slate-200 pb-2">
                <Droplets className="w-4 h-4" />
                <span>Water Supply & Sanitation</span>
              </div>
              <div className="text-xs space-y-2 text-slate-700">
                <div className="flex justify-between">
                  <span className="text-slate-500">Tap Water Coverage:</span>
                  <span className="font-semibold">{village.tap_water_coverage_pct}%</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Drainage Type:</span>
                  <span className="font-semibold">{village.drainage_type}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Household Latrines:</span>
                  <span className="font-semibold">{village.latrine_coverage_pct}%</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Solid Waste Management:</span>
                  <span className={village.solid_waste_management ? 'text-emerald-600 font-semibold' : 'text-rose-600 font-semibold'}>
                    {village.solid_waste_management ? 'Available' : 'Missing'}
                  </span>
                </div>
              </div>
            </div>

            {/* Roads & Power */}
            <div className="bg-slate-50/70 border border-slate-200 rounded-xl p-4 space-y-3">
              <div className="flex items-center gap-2 text-sm font-semibold text-amber-600 border-b border-slate-200 pb-2">
                <Zap className="w-4 h-4" />
                <span>Power & Connectivity</span>
              </div>
              <div className="text-xs space-y-2 text-slate-700">
                <div className="flex justify-between">
                  <span className="text-slate-500">Domestic Power:</span>
                  <span className="font-semibold">{village.electricity_domestic_hrs} hrs/day</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Agricultural Feeder:</span>
                  <span className="font-semibold">{village.electricity_agri_hrs} hrs/day</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Pucca Road Access:</span>
                  <span className={village.pucca_road_access ? 'text-emerald-600 font-semibold' : 'text-rose-600 font-semibold'}>
                    {village.pucca_road_access ? 'Connected' : 'Unpaved / Kutcha'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Distance to Taluka HQ:</span>
                  <span className="font-semibold">{village.distance_to_subdistrict_hq_km} km</span>
                </div>
              </div>
            </div>

            {/* Healthcare */}
            <div className="bg-slate-50/70 border border-slate-200 rounded-xl p-4 space-y-3">
              <div className="flex items-center gap-2 text-sm font-semibold text-rose-600 border-b border-slate-200 pb-2">
                <HeartPulse className="w-4 h-4" />
                <span>Healthcare Accessibility</span>
              </div>
              <div className="text-xs space-y-2 text-slate-700">
                <div className="flex justify-between">
                  <span className="text-slate-500">Primary Health Centre (PHC):</span>
                  <span className="font-semibold">
                    {village.distance_to_phc_km === 0 ? 'Located in village' : `${village.distance_to_phc_km} km away`}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Sub-Centre Facility:</span>
                  <span className={village.sub_centre_available ? 'text-emerald-600 font-semibold' : 'text-rose-600 font-semibold'}>
                    {village.sub_centre_available ? 'Available' : 'None'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Sub-District Hospital:</span>
                  <span className="font-semibold">{village.distance_to_hospital_km} km</span>
                </div>
              </div>
            </div>

            {/* Education & Services */}
            <div className="bg-slate-50/70 border border-slate-200 rounded-xl p-4 space-y-3">
              <div className="flex items-center gap-2 text-sm font-semibold text-emerald-600 border-b border-slate-200 pb-2">
                <GraduationCap className="w-4 h-4" />
                <span>Education & Facilities</span>
              </div>
              <div className="text-xs space-y-2 text-slate-700">
                <div className="flex justify-between">
                  <span className="text-slate-500">Primary Schools:</span>
                  <span className="font-semibold">{village.primary_school_count}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Middle Schools:</span>
                  <span className="font-semibold">{village.middle_school_count}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Bank / ATM Facility:</span>
                  <span className={village.bank_or_atm_available ? 'text-emerald-600 font-semibold' : 'text-slate-500'}>
                    {village.bank_or_atm_available ? 'Available' : 'None'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Common Service Centre (CSC):</span>
                  <span className={village.internet_csc_available ? 'text-emerald-600 font-semibold' : 'text-slate-500'}>
                    {village.internet_csc_available ? 'Yes' : 'No'}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Footer Actions */}
        <div className="p-6 border-t border-slate-200 bg-slate-50 flex flex-wrap gap-3 justify-end sticky bottom-0">
          <button
            onClick={() => {
              onOpenShap(village);
              onClose();
            }}
            className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold flex items-center gap-2 transition shadow-sm"
          >
            <ExternalLink className="w-4 h-4" />
            Explain Priority with SHAP
          </button>
          <button
            onClick={() => {
              onOpenSim(village);
              onClose();
            }}
            className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center gap-2 transition shadow-sm"
          >
            <ExternalLink className="w-4 h-4" />
            Launch What-If Simulator
          </button>
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-xl bg-white border border-slate-200 hover:bg-slate-100 text-slate-700 text-xs font-medium transition shadow-sm"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
