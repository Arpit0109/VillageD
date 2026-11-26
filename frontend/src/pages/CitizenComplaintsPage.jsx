import React, { useState, useEffect, useRef } from 'react';
import {
  MessageSquareWarning,
  Send,
  Sparkles,
  CheckCircle2,
  AlertTriangle,
  Clock,
  Filter,
  RefreshCw,
  Tag,
  Building,
  Sliders,
  Languages,
  Check,
  Edit3,
  X,
  ShieldCheck,
  BarChart3
} from 'lucide-react';
import {
  getComplaints,
  submitComplaint,
  classifyComplaint,
  getComplaintMetrics,
  getTalukas,
  overrideComplaint
} from '../services/api';

const CATEGORY_COLORS = {
  'Water': 'bg-blue-50 text-blue-700 border-blue-200',
  'Water Supply': 'bg-blue-50 text-blue-700 border-blue-200',
  'Roads': 'bg-emerald-50 text-emerald-700 border-emerald-200',
  'Roads & Transport': 'bg-emerald-50 text-emerald-700 border-emerald-200',
  'Electricity': 'bg-amber-50 text-amber-700 border-amber-200',
  'Sanitation': 'bg-purple-50 text-purple-700 border-purple-200',
  'Sanitation & Waste': 'bg-purple-50 text-purple-700 border-purple-200',
  'Healthcare': 'bg-rose-50 text-rose-700 border-rose-200',
  'Education': 'bg-cyan-50 text-cyan-700 border-cyan-200',
};

const URGENCY_COLORS = {
  Critical: 'bg-rose-50 text-rose-700 border-rose-200',
  High: 'bg-orange-50 text-orange-700 border-orange-200',
  Medium: 'bg-amber-50 text-amber-700 border-amber-200',
  Low: 'bg-slate-100 text-slate-600 border-slate-200',
};

const PRESET_QUERIES = [
  {
    label: '💧 Drinking Water Borewell (EN)',
    text: 'Main drinking water borewell has broken down and women must walk 2 km daily to fetch muddy water.',
    lang: 'English'
  },
  {
    label: '🛣️ मुख्य डांबरी रस्ता खड्डे (MR)',
    text: 'गावाला जोडणारा मुख्य डांबरी रस्ता पूर्ण उखडला असून जागोजागी मोठे खड्डे पडले आहेत, बस गावात येत नाही.',
    lang: 'Marathi'
  },
  {
    label: '⚡ ट्रांसफार्मर व अंधार (HI)',
    text: 'गांव का ट्रांसफार्मर फुक गया है और पूरा गांव पिछले तीन दिनों से घने अंधेरे में डूबा है, फसल सूख रही है।',
    lang: 'Hindi'
  },
  {
    label: '🏥 प्राथमिक आरोग्य केंद्र डॉक्टर (MR)',
    text: 'प्राथमिक आरोग्य केंद्रात रात्रीच्या वेळी डॉक्टर हजर नसतात, सर्पदंशाचे इंजेक्शन आणि औषधे उपलब्ध नाहीत.',
    lang: 'Marathi'
  },
  {
    label: '❓ Ambiguous / Low Conf Query',
    text: 'आमच्या अर्जाचे काय झाले कृपया सांगा, खूप दिवस झाले काहीच माहिती नाही.',
    lang: 'Ambiguous'
  }
];

export default function CitizenComplaintsPage({ selectedVillage }) {
  const [complaints, setComplaints] = useState([]);
  const [metrics, setMetrics] = useState(null);
  const [talukas, setTalukas] = useState([]);
  const [loading, setLoading] = useState(true);

  // Filters
  const [filterCategory, setFilterCategory] = useState('All');
  const [filterUrgency, setFilterUrgency] = useState('All');
  const [filterStatus, setFilterStatus] = useState('All');

  // Interactive Classifier Bench
  const [testText, setTestText] = useState(
    'Main drinking water borewell pump broken in ward 3 since five days. Villagers walking 2km to fetch muddy well water.'
  );
  const [confidenceThreshold, setConfidenceThreshold] = useState(0.50);
  const [classifiedResult, setClassifiedResult] = useState(null);
  const [classifying, setClassifying] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const classificationRequest = useRef(0);
  const classificationTimer = useRef(null);

  // New Complaint Form
  const [newVillageName, setNewVillageName] = useState(selectedVillage?.village_name || 'Besa');
  const [newTaluka, setNewTaluka] = useState(selectedVillage?.taluka_name || selectedVillage?.sub_district || 'Nagpur Rural');
  const [newCitizenName, setNewCitizenName] = useState('Ramesh Patil');
  const [newComplaintText, setNewComplaintText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitSuccess, setSubmitSuccess] = useState(false);

  useEffect(() => {
    if (selectedVillage) {
      setNewVillageName(selectedVillage.village_name || '');
      setNewTaluka(selectedVillage.taluka_name || selectedVillage.sub_district || 'Nagpur Rural');
    }
  }, [selectedVillage]);

  // Manual Override Modal
  const [overrideModalOpen, setOverrideModalOpen] = useState(false);
  const [selectedComplaint, setSelectedComplaint] = useState(null);
  const [overrideCategory, setOverrideCategory] = useState('Water');
  const [overridePriority, setOverridePriority] = useState('High');
  const [overrideNotes, setOverrideNotes] = useState('');
  const [savingOverride, setSavingOverride] = useState(false);

  useEffect(() => {
    fetchData();
    handleClassifyText(testText, confidenceThreshold);
    return () => clearTimeout(classificationTimer.current);
  }, []);

  useEffect(() => {
    fetchComplaints();
  }, [filterCategory, filterUrgency, filterStatus]);

  const fetchData = async () => {
    try {
      const [mRes, tRes] = await Promise.all([getComplaintMetrics(), getTalukas()]);
      setMetrics(mRes.data);
      const talukaData = Array.isArray(tRes.data) ? tRes.data : (tRes.data?.items || tRes.data?.talukas || []);
      setTalukas(talukaData.map((item) => typeof item === 'string' ? { taluka_name: item } : item));
    } catch (err) {
      console.error('Error fetching initial data:', err);
      setErrorMessage('Could not load complaint metrics or talukas.');
    }
  };

  const fetchComplaints = async () => {
    setLoading(true);
    try {
      const res = await getComplaints({
        category: filterCategory,
        urgency: filterUrgency,
        status: filterStatus,
        limit: 80,
      });
      setComplaints(Array.isArray(res.data) ? res.data : (res.data?.items || []));
    } catch (err) {
      console.error('Failed to fetch complaints:', err);
      setComplaints([]);
      setErrorMessage('Could not load the complaint queue.');
    } finally {
      setLoading(false);
    }
  };

  const handleClassifyText = async (text, threshold = confidenceThreshold) => {
    if (!text || !text.trim()) return;
    const requestId = ++classificationRequest.current;
    setClassifying(true);
    try {
      const res = await classifyComplaint(text, threshold);
      if (requestId === classificationRequest.current) setClassifiedResult(res.data);
    } catch (err) {
      console.error('Classification error:', err);
      if (requestId === classificationRequest.current) setErrorMessage('Complaint classification failed. Please try again.');
    } finally {
      if (requestId === classificationRequest.current) setClassifying(false);
    }
  };

  const scheduleClassification = (text) => {
    setTestText(text);
    clearTimeout(classificationTimer.current);
    if (!text.trim()) {
      classificationRequest.current += 1;
      setClassifiedResult(null);
      setClassifying(false);
      return;
    }
    classificationTimer.current = setTimeout(() => handleClassifyText(text, confidenceThreshold), 450);
  };

  const handleFormSubmit = async (e) => {
    e.preventDefault();
    if (!newComplaintText.trim()) return;
    setSubmitting(true);
    try {
      await submitComplaint({
        village_name: newVillageName,
        taluka_name: newTaluka,
        citizen_name: newCitizenName,
        raw_text: newComplaintText,
      });
      setSubmitSuccess(true);
      setNewComplaintText('');
      fetchComplaints();
      setTimeout(() => setSubmitSuccess(false), 4000);
    } catch (err) {
      console.error('Complaint submission error:', err);
      setErrorMessage(err.response?.data?.detail || 'Complaint submission failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const openOverrideModal = (complaint) => {
    setSelectedComplaint(complaint);
    setOverrideCategory(complaint.category || complaint.predicted_category || 'Water');
    setOverridePriority(complaint.priority || complaint.urgency_level || 'Medium');
    setOverrideNotes('');
    setOverrideModalOpen(true);
  };

  const handleSaveOverride = async () => {
    if (!selectedComplaint) return;
    setSavingOverride(true);
    try {
      await overrideComplaint(selectedComplaint.id, {
        category: overrideCategory,
        priority: overridePriority,
        notes: overrideNotes,
      });
      setOverrideModalOpen(false);
      fetchComplaints();
    } catch (err) {
      console.error('Failed to save manual override:', err);
    } finally {
      setSavingOverride(false);
    }
  };

  return (
    <div className="space-y-6">
      {errorMessage && (
        <div className="flex items-center justify-between rounded-lg border border-rose-200 bg-rose-50 px-4 py-2 text-xs text-rose-700">
          <span>{errorMessage}</span>
          <button type="button" onClick={() => setErrorMessage('')} aria-label="Dismiss error">
            <X className="h-4 w-4" />
          </button>
        </div>
      )}
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-2.5">
            <MessageSquareWarning className="w-7 h-7 text-blue-600" />
            DistilBERT Multilingual Citizen Grievance Classifier
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Real Transformer NLP Classification (English • मराठी Marathi • हिंदी Hindi) • 6 Rural Infrastructure Sectors
          </p>
        </div>

        {metrics && (
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-xs px-3 py-1 rounded-lg bg-blue-50 text-blue-700 border border-blue-200 font-mono font-medium">
              Model: {metrics.model || 'distilbert-base-multilingual-cased'}
            </span>
          </div>
        )}
      </div>

      {/* Top Split: Live Classifier Bench & Grievance Submission */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Real-Time DistilBERT Inference Bench */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-emerald-600" />
              <h3 className="text-sm font-semibold text-slate-900">Live Multilingual Inference Bench</h3>
            </div>
            <div className="flex items-center gap-1.5 text-[11px] font-mono text-slate-600 bg-slate-100 px-2 py-0.5 rounded border border-slate-200">
              <Languages className="w-3.5 h-3.5 text-blue-600" />
              EN • MR • HI
            </div>
          </div>

          {/* Quick Presets */}
          <div>
            <label className="text-[11px] text-slate-500 block mb-1.5 font-medium">Quick Test Scenarios:</label>
            <div className="flex flex-wrap gap-1.5">
              {PRESET_QUERIES.map((preset, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => {
                    setTestText(preset.text);
                    handleClassifyText(preset.text, confidenceThreshold);
                  }}
                  className="px-2.5 py-1 text-[11px] rounded-lg bg-slate-50 border border-slate-200 hover:border-blue-400 text-slate-700 hover:text-blue-700 transition"
                >
                  {preset.label}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <label className="text-xs text-slate-500 block">Enter Citizen Complaint Text:</label>
            <textarea
              rows={3}
              value={testText}
              onChange={(e) => {
                setTestText(e.target.value);
                scheduleClassification(e.target.value);
              }}
              placeholder="e.g. Broken water pipe, low voltage transformer, school roof leak..."
              className="w-full bg-white border border-slate-200 rounded-lg p-3 text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 shadow-sm font-sans"
            />
          </div>

          {/* Confidence Threshold Slider */}
          <div className="flex items-center justify-between text-xs text-slate-600 bg-slate-50 p-2.5 rounded-lg border border-slate-200">
            <div className="flex items-center gap-2">
              <Sliders className="w-3.5 h-3.5 text-slate-500" />
              <span>Manual Review Confidence Threshold:</span>
            </div>
            <div className="flex items-center gap-3">
              <input
                type="range"
                min="0.30"
                max="0.80"
                step="0.05"
                value={confidenceThreshold}
                onChange={(e) => {
                  const val = parseFloat(e.target.value);
                  setConfidenceThreshold(val);
                  handleClassifyText(testText, val);
                }}
                className="w-24 accent-blue-600 cursor-pointer"
              />
              <span className="font-mono text-blue-700 font-semibold w-10 text-right">
                {(confidenceThreshold * 100).toFixed(0)}%
              </span>
            </div>
          </div>

          {/* Classification Output Box */}
          {classifiedResult && (
            <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs text-slate-500">Predicted Infrastructure Sector:</span>
                <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${CATEGORY_COLORS[classifiedResult.predicted_category] || 'bg-slate-100 text-slate-800'}`}>
                  {classifiedResult.predicted_category}
                </span>
              </div>

              <div className="flex justify-between items-center text-xs">
                <span className="text-slate-500">Confidence Score:</span>
                <span className={`font-mono font-bold ${classifiedResult.confidence >= confidenceThreshold ? 'text-emerald-700' : 'text-amber-700'}`}>
                  {(classifiedResult.confidence * 100).toFixed(1)}%
                </span>
              </div>

              {/* Confidence Progress Bar */}
              <div className="w-full bg-slate-200 rounded-full h-1.5 overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-300 ${classifiedResult.confidence >= confidenceThreshold ? 'bg-emerald-600' : 'bg-amber-500'}`}
                  style={{ width: `${Math.min(100, Math.max(5, classifiedResult.confidence * 100))}%` }}
                />
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs pt-1">
                <div className="flex justify-between items-center">
                  <span className="text-slate-500">Detected Language:</span>
                  <span className="px-2 py-0.5 rounded text-[10px] font-mono uppercase bg-white text-slate-700 border border-slate-200 shadow-sm">
                    {classifiedResult.language === 'mr' ? 'Marathi (मराठी)' : classifiedResult.language === 'hi' ? 'Hindi (हिंदी)' : 'English'}
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-slate-500">Calculated Severity:</span>
                  <span className={`px-2 py-0.5 rounded text-[10px] font-semibold border ${URGENCY_COLORS[classifiedResult.severity || classifiedResult.urgency_level] || 'bg-slate-100 text-slate-800'}`}>
                    {classifiedResult.severity || classifiedResult.urgency_level}
                  </span>
                </div>
              </div>

              {/* Status Badge */}
              <div className="flex items-center justify-between text-xs pt-1 border-t border-slate-200">
                <span className="text-slate-500">Processing Status:</span>
                <span className={`px-2 py-0.5 rounded text-[11px] font-medium ${classifiedResult.requires_manual_review ? 'bg-amber-50 text-amber-800 border border-amber-200' : 'bg-emerald-50 text-emerald-800 border border-emerald-200'}`}>
                  {classifiedResult.requires_manual_review ? '⚠️ Flagged for Officer Review' : '✓ Automatically Classified'}
                </span>
              </div>

              {/* Probabilities Distribution */}
              {classifiedResult.probabilities && (
                <div className="space-y-1.5 pt-2 border-t border-slate-200">
                  <span className="text-[11px] text-slate-500 block font-medium">Class Probabilities:</span>
                  <div className="grid grid-cols-3 gap-2">
                    {Object.entries(classifiedResult.probabilities).map(([cat, prob]) => (
                      <div key={cat} className="bg-white p-1.5 rounded border border-slate-200 text-[10px] shadow-sm">
                        <div className="flex justify-between text-slate-700">
                          <span className="truncate">{cat}</span>
                          <span className="font-mono text-blue-700 font-semibold">{(prob * 100).toFixed(0)}%</span>
                        </div>
                        <div className="w-full bg-slate-100 rounded-full h-1 mt-1 overflow-hidden">
                          <div
                            className="bg-blue-600 h-full rounded-full"
                            style={{ width: `${Math.min(100, prob * 100)}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="pt-2 border-t border-slate-200 text-[11px] text-slate-700">
                <strong className="text-blue-700">Assigned Department:</strong> {classifiedResult.suggested_department}
              </div>
            </div>
          )}
        </div>

        {/* Citizen Grievance Submission Form */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <div className="flex items-center gap-2">
              <MessageSquareWarning className="w-4 h-4 text-emerald-600" />
              <h3 className="text-sm font-semibold text-slate-900">File New Rural Citizen Grievance</h3>
            </div>
            <span className="text-[10px] text-slate-500">Nagpur District Administration</span>
          </div>

          <form onSubmit={handleFormSubmit} className="space-y-3">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="text-[11px] text-slate-600 block mb-1">Village Name:</label>
                <input
                  type="text"
                  required
                  value={newVillageName}
                  onChange={(e) => setNewVillageName(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-lg px-3 py-1.5 text-xs text-slate-800 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 shadow-sm"
                />
              </div>

              <div>
                <label className="text-[11px] text-slate-600 block mb-1">Taluka:</label>
                <select
                  value={newTaluka}
                  onChange={(e) => setNewTaluka(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 text-xs text-slate-800 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 shadow-sm"
                >
                  {talukas.map((t) => (
                    <option key={t.taluka_name} value={t.taluka_name}>
                      {t.taluka_name}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label className="text-[11px] text-slate-600 block mb-1">Citizen / Complainant Name:</label>
              <input
                type="text"
                value={newCitizenName}
                onChange={(e) => setNewCitizenName(e.target.value)}
                className="w-full bg-white border border-slate-200 rounded-lg px-3 py-1.5 text-xs text-slate-800 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 shadow-sm"
              />
            </div>

            <div>
              <label className="text-[11px] text-slate-600 block mb-1">Complaint Narrative (English, Marathi or Hindi):</label>
              <textarea
                required
                rows={3}
                value={newComplaintText}
                onChange={(e) => setNewComplaintText(e.target.value)}
                placeholder="Describe the village infrastructure issue in Marathi, Hindi, or English..."
                className="w-full bg-white border border-slate-200 rounded-lg p-3 text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 shadow-sm"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-xs font-semibold text-white flex items-center justify-center gap-2 shadow-sm transition cursor-pointer"
            >
              <Send className="w-3.5 h-3.5" />
              {submitting ? 'Running DistilBERT & Storing...' : 'Submit Grievance to AI Pipeline'}
            </button>

            {submitSuccess && (
              <p className="text-xs text-emerald-700 text-center flex items-center justify-center gap-1 font-medium">
                <CheckCircle2 className="w-3.5 h-3.5" /> Grievance filed, categorized by DistilBERT & stored in DB!
              </p>
            )}
          </form>
        </div>
      </div>

      {/* Complaints List with Filters & Manual Correction */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-100 pb-3">
          <div>
            <h3 className="text-base font-semibold text-slate-900">Active Grievance Queue</h3>
            <p className="text-xs text-slate-500">Classified citizen reports stored across Nagpur District rural villages</p>
          </div>

          <div className="flex items-center gap-2 flex-wrap">
            <select
              value={filterCategory}
              onChange={(e) => setFilterCategory(e.target.value)}
              className="bg-white border border-slate-200 rounded-lg text-xs text-slate-700 px-2.5 py-1.5 shadow-sm"
            >
              <option value="All">All Sectors</option>
              <option value="Water">Water</option>
              <option value="Roads">Roads</option>
              <option value="Electricity">Electricity</option>
              <option value="Sanitation">Sanitation</option>
              <option value="Healthcare">Healthcare</option>
              <option value="Education">Education</option>
            </select>

            <select
              value={filterUrgency}
              onChange={(e) => setFilterUrgency(e.target.value)}
              className="bg-white border border-slate-200 rounded-lg text-xs text-slate-700 px-2.5 py-1.5 shadow-sm"
            >
              <option value="All">All Urgency</option>
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>

            <select
              value={filterStatus}
              onChange={(e) => setFilterStatus(e.target.value)}
              className="bg-white border border-slate-200 rounded-lg text-xs text-slate-700 px-2.5 py-1.5 shadow-sm"
            >
              <option value="All">All Statuses</option>
              <option value="Pending">Pending</option>
              <option value="Uncertain">Uncertain / Needs Review</option>
              <option value="In_Progress">In Progress</option>
              <option value="Resolved">Resolved</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 max-h-[500px] overflow-y-auto pr-1">
          {loading ? (
            <div className="col-span-2 py-12 text-center text-slate-500 text-xs">
              <RefreshCw className="w-6 h-6 animate-spin mx-auto mb-2 text-blue-600" />
              Loading complaints...
            </div>
          ) : complaints.length === 0 ? (
            <div className="col-span-2 py-12 text-center text-slate-500 text-xs">
              No complaints match the selected filter.
            </div>
          ) : (
            complaints.map((c) => {
              const isUncertain = (c.status && c.status.toLowerCase().includes('uncertain')) || (c.confidence_score && c.confidence_score < 0.50);
              return (
                <div
                  key={c.id}
                  className={`p-4 rounded-xl bg-white border ${isUncertain ? 'border-amber-300 bg-amber-50/40' : 'border-slate-200'} space-y-2.5 hover:border-blue-400 shadow-sm transition`}
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-[10px] font-mono text-slate-500">{c.complaint_code || c.complaint_id}</span>
                        {isUncertain && (
                          <span className="px-1.5 py-0.2 rounded text-[9px] font-bold bg-amber-100 text-amber-800 border border-amber-200">
                            NEEDS REVIEW
                          </span>
                        )}
                      </div>
                      <h4 className="text-xs font-bold text-slate-900 mt-0.5">
                        {c.village_name} <span className="font-normal text-slate-500">({c.taluka_name})</span>
                      </h4>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-semibold border ${CATEGORY_COLORS[c.category || c.predicted_category] || 'bg-slate-100 text-slate-700'}`}>
                        {c.category || c.predicted_category}
                      </span>
                      <span className={`px-2 py-0.5 rounded text-[10px] font-semibold border ${URGENCY_COLORS[c.priority || c.urgency_level] || 'bg-slate-100 text-slate-700'}`}>
                        {c.priority || c.urgency_level}
                      </span>
                    </div>
                  </div>

                  <p className="text-xs text-slate-700 leading-relaxed italic">
                    "{c.raw_text || c.complaint_text}"
                  </p>

                  <div className="flex items-center justify-between text-[11px] text-slate-500 pt-2 border-t border-slate-100">
                    <span className="font-mono text-blue-700 font-semibold">
                      Confidence: {((c.confidence_score ?? 0.9) * 100).toFixed(0)}%
                    </span>
                    <button
                      onClick={() => openOverrideModal(c)}
                      className="px-2.5 py-1 rounded bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 flex items-center gap-1 text-[11px] shadow-sm transition cursor-pointer"
                    >
                      <Edit3 className="w-3 h-3 text-blue-600" />
                      Manual Correction
                    </button>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>

      {/* Officer Manual Override Modal */}
      {overrideModalOpen && selectedComplaint && (
        <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white border border-slate-200 rounded-2xl max-w-md w-full p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-blue-600" />
                <h3 className="text-base font-semibold text-slate-900">Officer Manual Override</h3>
              </div>
              <button
                onClick={() => setOverrideModalOpen(false)}
                className="text-slate-400 hover:text-slate-700"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-1 text-xs">
              <span className="text-slate-500">Original Complaint Text:</span>
              <p className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-slate-800 italic">
                "{selectedComplaint.raw_text || selectedComplaint.complaint_text}"
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-[11px] text-slate-600 block mb-1">Corrected Category:</label>
                <select
                  value={overrideCategory}
                  onChange={(e) => setOverrideCategory(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-lg p-2 text-xs text-slate-800 focus:outline-none focus:border-blue-500 shadow-sm"
                >
                  <option value="Water">Water</option>
                  <option value="Roads">Roads</option>
                  <option value="Electricity">Electricity</option>
                  <option value="Sanitation">Sanitation</option>
                  <option value="Healthcare">Healthcare</option>
                  <option value="Education">Education</option>
                </select>
              </div>

              <div>
                <label className="text-[11px] text-slate-600 block mb-1">Corrected Urgency Priority:</label>
                <select
                  value={overridePriority}
                  onChange={(e) => setOverridePriority(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-lg p-2 text-xs text-slate-800 focus:outline-none focus:border-blue-500 shadow-sm"
                >
                  <option value="Critical">Critical</option>
                  <option value="High">High</option>
                  <option value="Medium">Medium</option>
                  <option value="Low">Low</option>
                </select>
              </div>
            </div>

            <div>
              <label className="text-[11px] text-slate-600 block mb-1">Officer Justification / Notes:</label>
              <textarea
                rows={2}
                value={overrideNotes}
                onChange={(e) => setOverrideNotes(e.target.value)}
                placeholder="Optional notes for audit trail..."
                className="w-full bg-white border border-slate-200 rounded-lg p-2 text-xs text-slate-800 focus:outline-none focus:border-blue-500 shadow-sm"
              />
            </div>

            <div className="flex justify-end gap-2 pt-2 border-t border-slate-100">
              <button
                type="button"
                onClick={() => setOverrideModalOpen(false)}
                className="px-4 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 text-xs text-slate-700 font-medium"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={savingOverride}
                onClick={handleSaveOverride}
                className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-xs text-white font-semibold flex items-center gap-1.5 shadow-sm"
              >
                <Check className="w-4 h-4" />
                {savingOverride ? 'Saving...' : 'Apply Correction'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
