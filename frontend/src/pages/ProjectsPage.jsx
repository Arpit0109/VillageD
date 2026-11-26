import React, { useState, useEffect } from 'react';
import {
  Briefcase,
  Plus,
  Filter,
  RefreshCw,
  CheckCircle2,
  Clock,
  AlertCircle,
  Building,
  DollarSign,
  TrendingUp,
  X,
  Send,
  Edit,
  Trash2,
  Eye,
  Search,
  Star,
  Users,
  Calendar,
  Check,
  ShieldCheck,
  AlertTriangle
} from 'lucide-react';
import StatCard from '../components/StatCard';
import DataTable from '../components/DataTable';
import LoadingSpinner from '../components/LoadingSpinner';
import ErrorState from '../components/ErrorState';
import {
  getProjects,
  createProject,
  updateProject,
  deleteProject,
  updateProjectStatus,
  getProjectStatistics,
  getVillages,
  getTalukas
} from '../services/api';

const SECTORS = ['Water', 'Roads', 'Education', 'Healthcare', 'Sanitation', 'Electricity'];
const STATUSES = ['Proposed', 'Approved', 'In Progress', 'Completed', 'Deferred'];

const STATUS_COLORS = {
  Proposed: 'bg-slate-100 text-slate-700 border-slate-200',
  Approved: 'bg-blue-50 text-blue-700 border-blue-200',
  'In Progress': 'bg-amber-50 text-amber-700 border-amber-200',
  Completed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  Deferred: 'bg-rose-50 text-rose-700 border-rose-200',
};

const SECTOR_COLORS = {
  Water: 'bg-blue-50 text-blue-700 border-blue-200',
  Roads: 'bg-cyan-50 text-cyan-700 border-cyan-200',
  Education: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  Healthcare: 'bg-rose-50 text-rose-700 border-rose-200',
  Sanitation: 'bg-purple-50 text-purple-700 border-purple-200',
  Electricity: 'bg-amber-50 text-amber-700 border-amber-200',
};

export default function ProjectsPage() {
  const [projects, setProjects] = useState([]);
  const [stats, setStats] = useState(null);
  const [villages, setVillages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Filters & Sorting & Pagination
  const [search, setSearch] = useState('');
  const [selectedVillageId, setSelectedVillageId] = useState('All');
  const [selectedSector, setSelectedSector] = useState('All');
  const [selectedStatus, setSelectedStatus] = useState('All');
  const [sortBy, setSortBy] = useState('priority'); // 'priority', 'cost', 'impact', 'beneficiaries'
  const [sortOrder, setSortOrder] = useState('desc');
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const limit = 25;

  // Add / Edit Modal State
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [modalMode, setModalMode] = useState('create'); // 'create' or 'edit'
  const [selectedProject, setSelectedProject] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [toastMessage, setToastMessage] = useState(null);
  const [toastType, setToastType] = useState('success');

  // View Details Modal
  const [viewProject, setViewProject] = useState(null);

  // Delete Confirmation Modal
  const [deleteCandidate, setDeleteCandidate] = useState(null);
  const [deleting, setDeleting] = useState(false);

  // Form Fields
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    village_id: 1,
    sector: 'Water',
    estimated_cost: 1500000, // in INR
    beneficiaries_count: 500,
    priority: 3,
    expected_impact: 75.0,
    duration_months: 6,
    status: 'Proposed',
    is_eligible: true,
  });

  useEffect(() => {
    fetchInitialData();
  }, []);

  useEffect(() => {
    fetchProjects();
  }, [search, selectedVillageId, selectedSector, selectedStatus, sortBy, sortOrder, currentPage]);

  const showToast = (msg, type = 'success') => {
    setToastMessage(msg);
    setToastType(type);
    setTimeout(() => setToastMessage(null), 4000);
  };

  const fetchInitialData = async () => {
    try {
      const [vRes, sRes] = await Promise.all([
        getVillages({ limit: 150 }),
        getProjectStatistics()
      ]);
      setVillages(vRes.data?.items || vRes.data || []);
      setStats(sRes.data);
    } catch (err) {
      console.error('Failed to load initial data:', err);
    }
  };

  const fetchStats = async () => {
    try {
      const res = await getProjectStatistics();
      setStats(res.data);
    } catch (err) {
      console.error('Failed to update stats:', err);
    }
  };

  const fetchProjects = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = {
        page: currentPage,
        limit: limit,
        paginated: true,
        sort_by: sortBy,
        sort_order: sortOrder,
      };
      if (search.trim()) params.search = search.trim();
      if (selectedVillageId !== 'All') params.village_id = parseInt(selectedVillageId, 10);
      if (selectedSector !== 'All') params.sector = selectedSector;
      if (selectedStatus !== 'All') params.status = selectedStatus;

      const res = await getProjects(params);
      if (res.data?.items) {
        setProjects(res.data.items);
        setTotalCount(res.data.total);
        setTotalPages(res.data.total_pages || 1);
      } else if (Array.isArray(res.data)) {
        setProjects(res.data);
        setTotalCount(res.data.length);
        setTotalPages(Math.ceil(res.data.length / limit) || 1);
      }
    } catch (err) {
      console.error('Failed to load projects:', err);
      setError('Unable to fetch registered projects from database.');
    } finally {
      setLoading(false);
    }
  };

  const openCreateModal = () => {
    setModalMode('create');
    setSelectedProject(null);
    setFormData({
      title: '',
      description: '',
      village_id: villages.length > 0 ? villages[0].id : 1,
      sector: 'Water',
      estimated_cost: 1500000,
      beneficiaries_count: 500,
      priority: 3,
      expected_impact: 75.0,
      duration_months: 6,
      status: 'Proposed',
      is_eligible: true,
    });
    setIsModalOpen(true);
  };

  const openEditModal = (p) => {
    setModalMode('edit');
    setSelectedProject(p);
    setFormData({
      title: p.title,
      description: p.description || '',
      village_id: p.village_id,
      sector: p.sector,
      estimated_cost: p.estimated_cost,
      beneficiaries_count: p.beneficiaries_count,
      priority: p.priority || 3,
      expected_impact: p.expected_impact || 75.0,
      duration_months: p.duration_months || 6,
      status: p.status || 'Proposed',
      is_eligible: p.is_eligible !== undefined ? p.is_eligible : true,
    });
    setIsModalOpen(true);
  };

  const handleFormSubmit = async (e) => {
    e.preventDefault();
    if (!formData.title.trim()) {
      showToast('Please provide a valid project title.', 'error');
      return;
    }
    if (Number(formData.estimated_cost) <= 0) {
      showToast('Estimated project cost must be greater than zero.', 'error');
      return;
    }

    setSubmitting(true);
    try {
      const payload = {
        title: formData.title.trim(),
        description: formData.description.trim(),
        village_id: parseInt(formData.village_id, 10),
        sector: formData.sector,
        estimated_cost: parseFloat(formData.estimated_cost),
        beneficiaries_count: parseInt(formData.beneficiaries_count, 10) || 0,
        priority: parseInt(formData.priority, 10),
        expected_impact: parseFloat(formData.expected_impact),
        duration_months: parseInt(formData.duration_months, 10),
        status: formData.status,
        is_eligible: formData.is_eligible,
      };

      if (modalMode === 'create') {
        await createProject(payload);
        showToast('New project created and persisted to database!');
      } else {
        await updateProject(selectedProject.id, payload);
        showToast(`Project #${selectedProject.id} updated successfully!`);
      }

      setIsModalOpen(false);
      fetchProjects();
      fetchStats();
    } catch (err) {
      console.error('Error saving project:', err);
      showToast(err.response?.data?.detail || 'Failed to save project. Ensure all fields are valid.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const handleQuickStatusChange = async (projectId, newStatus) => {
    try {
      await updateProjectStatus(projectId, newStatus);
      showToast(`Project #${projectId} status updated to '${newStatus}'!`);
      fetchProjects();
      fetchStats();
    } catch (err) {
      console.error('Error updating status:', err);
      showToast('Failed to update project status.', 'error');
    }
  };

  const confirmDelete = async () => {
    if (!deleteCandidate) return;
    setDeleting(true);
    try {
      await deleteProject(deleteCandidate.id);
      showToast(`Project '${deleteCandidate.title}' deleted successfully.`);
      setDeleteCandidate(null);
      fetchProjects();
      fetchStats();
    } catch (err) {
      console.error('Error deleting project:', err);
      showToast('Failed to delete project from database.', 'error');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Toast Notification */}
      {toastMessage && (
        <div
          className={`fixed top-4 right-4 z-[999] px-4 py-3 rounded-xl border shadow-lg flex items-center gap-2.5 text-xs font-semibold animate-fade-in ${
            toastType === 'success'
              ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
              : 'bg-rose-50 text-rose-800 border-rose-200'
          }`}
        >
          {toastType === 'success' ? (
            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
          ) : (
            <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
          )}
          <span>{toastMessage}</span>
        </div>
      )}

      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200">
        <div>
          <div className="flex items-center gap-2">
            <span className="p-2 rounded-lg bg-blue-50 border border-blue-200 text-blue-600">
              <Briefcase className="w-5 h-5" />
            </span>
            <div>
              <h1 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
                Rural Development Project Management
              </h1>
              <p className="text-xs text-slate-500">
                District Capital Expenditure & Scheme Tracking • Connected to PostgreSQL Database
              </p>
            </div>
          </div>
        </div>

        <button
          onClick={openCreateModal}
          className="flex items-center gap-2 px-4 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shadow-sm transition self-start sm:self-auto"
        >
          <Plus className="w-4 h-4" />
          Add New Project
        </button>
      </div>

      {/* Top Dynamic Statistics Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">
        <StatCard
          title="Total Projects"
          value={stats ? stats.total_projects : totalCount}
          subtitle="All Registered"
          icon={Briefcase}
          color="blue"
        />
        <StatCard
          title="Proposed"
          value={stats ? stats.proposed_projects : '-'}
          subtitle="Pending Sanction"
          icon={Clock}
          color="slate"
        />
        <StatCard
          title="Approved"
          value={stats ? stats.approved_projects : '-'}
          subtitle="Funded Schemes"
          icon={CheckCircle2}
          color="emerald"
        />
        <StatCard
          title="Completed"
          value={stats ? stats.completed_projects : '-'}
          subtitle="Finished Works"
          icon={Building}
          color="teal"
        />
        <StatCard
          title="Total Cost"
          value={stats ? `₹${stats.total_estimated_cost_lakhs}L` : '-'}
          subtitle="Capital Allocation"
          icon={DollarSign}
          color="emerald"
        />
        <StatCard
          title="Beneficiaries"
          value={stats ? stats.total_expected_beneficiaries.toLocaleString() : '-'}
          subtitle="Target Population"
          icon={Users}
          color="cyan"
        />
      </div>

      {/* Control & Search Toolbar */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          {/* Search Bar */}
          <div className="lg:col-span-2 relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Search by project name or code..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-900 pl-9 pr-3 py-2 focus:outline-none focus:border-blue-500 shadow-sm"
            />
            {search && (
              <button
                onClick={() => setSearch('')}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          {/* Village Filter */}
          <div>
            <select
              value={selectedVillageId}
              onChange={(e) => {
                setSelectedVillageId(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-800 px-3 py-2 focus:outline-none focus:border-blue-500 shadow-sm"
            >
              <option value="All">All Nagpur Villages</option>
              {villages.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.village_name} ({v.sub_district || v.taluka_name})
                </option>
              ))}
            </select>
          </div>

          {/* Sector Filter */}
          <div>
            <select
              value={selectedSector}
              onChange={(e) => {
                setSelectedSector(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-800 px-3 py-2 focus:outline-none focus:border-blue-500 shadow-sm"
            >
              <option value="All">All Sectors</option>
              {SECTORS.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>

          {/* Status Filter */}
          <div>
            <select
              value={selectedStatus}
              onChange={(e) => {
                setSelectedStatus(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-800 px-3 py-2 focus:outline-none focus:border-blue-500 shadow-sm"
            >
              <option value="All">All Statuses</option>
              {STATUSES.map((st) => (
                <option key={st} value={st}>{st}</option>
              ))}
            </select>
          </div>
        </div>

        {/* Sort Bar */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-100 text-xs">
          <div className="flex items-center gap-2">
            <span className="text-slate-500 font-medium">Sort by:</span>
            <select
              value={`${sortBy}-${sortOrder}`}
              onChange={(e) => {
                const [sb, so] = e.target.value.split('-');
                setSortBy(sb);
                setSortOrder(so);
                setCurrentPage(1);
              }}
              className="bg-white border border-slate-300 rounded-md text-xs text-slate-800 px-2.5 py-1 focus:outline-none focus:border-blue-500 shadow-xs"
            >
              <option value="priority-desc">Priority: High to Low</option>
              <option value="priority-asc">Priority: Low to High</option>
              <option value="cost-desc">Cost: Highest First</option>
              <option value="cost-asc">Cost: Lowest First</option>
              <option value="impact-desc">Impact Score: High to Low</option>
              <option value="beneficiaries-desc">Beneficiaries: Most Reach</option>
            </select>
          </div>

          <div className="flex items-center gap-3 text-slate-500">
            <span>
              Showing <strong className="text-slate-800">{projects.length}</strong> of <strong className="text-slate-800">{totalCount}</strong> projects
            </span>
            <button
              onClick={() => {
                fetchProjects();
                fetchStats();
              }}
              className="flex items-center gap-1 text-blue-600 hover:text-blue-800 font-medium"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Refresh
            </button>
          </div>
        </div>
      </div>

      {/* Main Project Listing Table */}
      <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-12 text-center">
            <LoadingSpinner message="Loading registered projects from database..." />
          </div>
        ) : error ? (
          <div className="p-8">
            <ErrorState message={error} onRetry={fetchProjects} />
          </div>
        ) : projects.length === 0 ? (
          <div className="p-12 text-center space-y-3">
            <Briefcase className="w-10 h-10 text-slate-300 mx-auto" />
            <h4 className="text-sm font-bold text-slate-800">No Projects Found</h4>
            <p className="text-xs text-slate-500">
              No development projects match the selected search and filter criteria.
            </p>
            <button
              onClick={openCreateModal}
              className="px-3 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-semibold"
            >
              Create Project
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead className="bg-slate-50 text-slate-600 text-[11px] uppercase tracking-wider border-b border-slate-200">
                <tr>
                  <th className="p-3 font-semibold">ID / Code</th>
                  <th className="p-3 font-semibold">Project Name & Village</th>
                  <th className="p-3 font-semibold">Sector</th>
                  <th className="p-3 font-semibold text-right">Estimated Cost</th>
                  <th className="p-3 font-semibold text-center">Priority</th>
                  <th className="p-3 font-semibold text-right">Beneficiaries</th>
                  <th className="p-3 font-semibold text-center">Impact</th>
                  <th className="p-3 font-semibold text-center">Status</th>
                  <th className="p-3 font-semibold text-center">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {projects.map((p) => {
                  const statusStyle = STATUS_COLORS[p.status] || STATUS_COLORS.Proposed;
                  const sectorStyle = SECTOR_COLORS[p.sector] || 'bg-slate-100 text-slate-700 border-slate-200';

                  return (
                    <tr key={p.id} className="hover:bg-slate-50 transition">
                      <td className="p-3 font-mono">
                        <span className="font-bold text-slate-900 block">#{p.id}</span>
                        <span className="text-[10px] text-slate-400">{p.project_code}</span>
                      </td>

                      <td className="p-3 max-w-xs">
                        <strong className="text-slate-900 font-semibold block line-clamp-1">{p.title}</strong>
                        <span className="text-[11px] text-slate-500">
                          {p.village_name || `Village #${p.village_id}`} ({p.taluka_name || p.sub_district || 'Nagpur Rural'})
                        </span>
                      </td>

                      <td className="p-3">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-semibold border ${sectorStyle}`}>
                          {p.sector}
                        </span>
                      </td>

                      <td className="p-3 text-right">
                        <strong className="text-emerald-700 font-mono block text-xs">
                          ₹{Number(p.estimated_cost || 0).toLocaleString('en-IN')}
                        </strong>
                        <span className="text-[10px] text-slate-400 font-mono">
                          (₹{(p.estimated_cost_lakhs || p.estimated_cost / 100000.0).toFixed(1)} L)
                        </span>
                      </td>

                      <td className="p-3 text-center">
                        <div className="flex items-center justify-center gap-0.5">
                          {[1, 2, 3, 4, 5].map((star) => (
                            <Star
                              key={star}
                              className={`w-3 h-3 ${
                                star <= (p.priority || 3)
                                  ? 'text-amber-500 fill-amber-500'
                                  : 'text-slate-200'
                              }`}
                            />
                          ))}
                        </div>
                        <span className="text-[10px] text-slate-500 font-mono mt-0.5 block">
                          Level {p.priority || 3}
                        </span>
                      </td>

                      <td className="p-3 text-right font-mono text-slate-800">
                        {p.beneficiaries_count ? p.beneficiaries_count.toLocaleString() : '-'}
                      </td>

                      <td className="p-3 text-center">
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-blue-50 text-blue-700 border border-blue-200">
                          {p.expected_impact ? p.expected_impact.toFixed(0) : '75'}/100
                        </span>
                      </td>

                      <td className="p-3 text-center">
                        <select
                          value={p.status || 'Proposed'}
                          onChange={(e) => handleQuickStatusChange(p.id, e.target.value)}
                          className={`text-[10px] font-semibold rounded-full px-2 py-0.5 border cursor-pointer outline-none ${statusStyle}`}
                        >
                          {STATUSES.map((st) => (
                            <option key={st} value={st}>{st}</option>
                          ))}
                        </select>
                      </td>

                      <td className="p-3 text-center">
                        <div className="flex items-center justify-center gap-1.5">
                          <button
                            onClick={() => setViewProject(p)}
                            title="View Project Dossier"
                            className="p-1 rounded text-slate-500 hover:text-blue-600 hover:bg-blue-50 transition"
                          >
                            <Eye className="w-3.5 h-3.5" />
                          </button>
                          <button
                            onClick={() => openEditModal(p)}
                            title="Edit Project"
                            className="p-1 rounded text-slate-500 hover:text-emerald-600 hover:bg-emerald-50 transition"
                          >
                            <Edit className="w-3.5 h-3.5" />
                          </button>
                          <button
                            onClick={() => setDeleteCandidate(p)}
                            title="Delete Project"
                            className="p-1 rounded text-slate-500 hover:text-rose-600 hover:bg-rose-50 transition"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination Bar */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between p-3 border-t border-slate-100 bg-slate-50 text-xs text-slate-600">
            <span>
              Page <strong className="text-slate-900">{currentPage}</strong> of <strong className="text-slate-900">{totalPages}</strong>
            </span>
            <div className="flex items-center gap-1.5">
              <button
                disabled={currentPage <= 1}
                onClick={() => setCurrentPage((prev) => Math.max(1, prev - 1))}
                className="px-3 py-1 rounded bg-white border border-slate-200 text-slate-700 hover:bg-slate-100 disabled:opacity-40 disabled:cursor-not-allowed shadow-xs font-medium"
              >
                Previous
              </button>
              <button
                disabled={currentPage >= totalPages}
                onClick={() => setCurrentPage((prev) => Math.min(totalPages, prev + 1))}
                className="px-3 py-1 rounded bg-white border border-slate-200 text-slate-700 hover:bg-slate-100 disabled:opacity-40 disabled:cursor-not-allowed shadow-xs font-medium"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Add / Edit Project Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 z-[1000] bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4 overflow-y-auto">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-2xl max-w-xl w-full p-6 space-y-4 my-8">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <span className="p-1.5 rounded-lg bg-blue-50 text-blue-600 border border-blue-200">
                  <Briefcase className="w-4 h-4" />
                </span>
                <h3 className="text-base font-bold text-slate-900">
                  {modalMode === 'create' ? 'Create New Rural Project' : `Edit Project #${selectedProject?.id}`}
                </h3>
              </div>
              <button
                onClick={() => setIsModalOpen(false)}
                className="p-1.5 text-slate-400 hover:text-slate-700 rounded-lg hover:bg-slate-100 transition"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleFormSubmit} className="space-y-4">
              {/* Project Name */}
              <div className="space-y-1">
                <label className="text-xs font-semibold text-slate-700 block">
                  Project Title / Name <span className="text-rose-500">*</span>
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g., Jal Jeevan Solar Piped Water Scheme"
                  value={formData.title}
                  onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                  className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-900 px-3 py-2 focus:border-blue-500 outline-none shadow-xs"
                />
              </div>

              {/* Description */}
              <div className="space-y-1">
                <label className="text-xs font-semibold text-slate-700 block">Project Description</label>
                <textarea
                  rows={2}
                  placeholder="Brief summary of planned civil works, beneficiaries, or targets..."
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-900 px-3 py-2 focus:border-blue-500 outline-none shadow-xs"
                />
              </div>

              {/* Village & Sector Grid */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label className="text-xs font-semibold text-slate-700 block">
                    Nagpur Rural Village <span className="text-rose-500">*</span>
                  </label>
                  <select
                    value={formData.village_id}
                    onChange={(e) => setFormData({ ...formData, village_id: parseInt(e.target.value, 10) })}
                    className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-900 px-3 py-2 focus:border-blue-500 outline-none shadow-xs"
                  >
                    {villages.map((v) => (
                      <option key={v.id} value={v.id}>
                        {v.village_name} ({v.sub_district || v.taluka_name})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1">
                  <label className="text-xs font-semibold text-slate-700 block">
                    Development Sector <span className="text-rose-500">*</span>
                  </label>
                  <select
                    value={formData.sector}
                    onChange={(e) => setFormData({ ...formData, sector: e.target.value })}
                    className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-900 px-3 py-2 focus:border-blue-500 outline-none shadow-xs"
                  >
                    {SECTORS.map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                </div>
              </div>

              {/* Cost & Beneficiaries Grid */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label className="text-xs font-semibold text-slate-700 block">
                    Estimated Cost (₹) <span className="text-rose-500">*</span>
                  </label>
                  <div className="relative">
                    <span className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 font-mono text-xs">₹</span>
                    <input
                      type="number"
                      min="10000"
                      step="50000"
                      required
                      value={formData.estimated_cost}
                      onChange={(e) => setFormData({ ...formData, estimated_cost: parseFloat(e.target.value) || 0 })}
                      className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-900 pl-7 pr-3 py-2 focus:border-blue-500 outline-none shadow-xs font-mono"
                    />
                  </div>
                  <span className="text-[10px] text-slate-400 font-mono">
                    = ₹{(formData.estimated_cost / 100000.0).toFixed(2)} Lakhs
                  </span>
                </div>

                <div className="space-y-1">
                  <label className="text-xs font-semibold text-slate-700 block">Expected Beneficiaries</label>
                  <input
                    type="number"
                    min="1"
                    value={formData.beneficiaries_count}
                    onChange={(e) => setFormData({ ...formData, beneficiaries_count: parseInt(e.target.value, 10) || 0 })}
                    className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-900 px-3 py-2 focus:border-blue-500 outline-none shadow-xs font-mono"
                  />
                </div>
              </div>

              {/* Priority, Impact & Duration Grid */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div className="space-y-1">
                  <label className="text-xs font-semibold text-slate-700 block">Priority (1–5)</label>
                  <select
                    value={formData.priority}
                    onChange={(e) => setFormData({ ...formData, priority: parseInt(e.target.value, 10) })}
                    className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-900 px-3 py-2 focus:border-blue-500 outline-none shadow-xs"
                  >
                    <option value="5">5 - Critical Priority</option>
                    <option value="4">4 - High Priority</option>
                    <option value="3">3 - Medium Priority</option>
                    <option value="2">2 - Low Priority</option>
                    <option value="1">1 - Minimal Priority</option>
                  </select>
                </div>

                <div className="space-y-1">
                  <label className="text-xs font-semibold text-slate-700 block">Impact Score (0–100)</label>
                  <input
                    type="number"
                    min="0"
                    max="100"
                    value={formData.expected_impact}
                    onChange={(e) => setFormData({ ...formData, expected_impact: parseFloat(e.target.value) || 0 })}
                    className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-900 px-3 py-2 focus:border-blue-500 outline-none shadow-xs font-mono"
                  />
                </div>

                <div className="space-y-1">
                  <label className="text-xs font-semibold text-slate-700 block">Duration (Months)</label>
                  <input
                    type="number"
                    min="1"
                    max="60"
                    value={formData.duration_months}
                    onChange={(e) => setFormData({ ...formData, duration_months: parseInt(e.target.value, 10) || 1 })}
                    className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-900 px-3 py-2 focus:border-blue-500 outline-none shadow-xs font-mono"
                  />
                </div>
              </div>

              {/* Status & Eligibility Grid */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 items-center pt-1 border-t border-slate-100">
                <div className="space-y-1">
                  <label className="text-xs font-semibold text-slate-700 block">Project Status</label>
                  <select
                    value={formData.status}
                    onChange={(e) => setFormData({ ...formData, status: e.target.value })}
                    className="w-full bg-white border border-slate-300 rounded-lg text-xs text-slate-900 px-3 py-2 focus:border-blue-500 outline-none shadow-xs"
                  >
                    {STATUSES.map((st) => (
                      <option key={st} value={st}>{st}</option>
                    ))}
                  </select>
                </div>

                <div className="flex items-center gap-2 pt-4">
                  <input
                    type="checkbox"
                    id="is_eligible"
                    checked={formData.is_eligible}
                    onChange={(e) => setFormData({ ...formData, is_eligible: e.target.checked })}
                    className="w-4 h-4 text-blue-600 rounded border-slate-300 focus:ring-blue-500 cursor-pointer"
                  />
                  <label htmlFor="is_eligible" className="text-xs font-medium text-slate-700 cursor-pointer">
                    Eligible for Budget Optimization
                  </label>
                </div>
              </div>

              {/* Action Buttons */}
              <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setIsModalOpen(false)}
                  className="px-4 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-medium transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-5 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shadow-sm transition flex items-center gap-1.5 disabled:opacity-50"
                >
                  {submitting ? (
                    <>
                      <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                      Saving to Database...
                    </>
                  ) : (
                    <>
                      <Check className="w-4 h-4" />
                      {modalMode === 'create' ? 'Create Project' : 'Save Changes'}
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* View Project Details Modal */}
      {viewProject && (
        <div className="fixed inset-0 z-[1000] bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-2xl max-w-lg w-full p-6 space-y-4">
            <div className="flex items-start justify-between border-b border-slate-100 pb-3">
              <div>
                <span className="text-[10px] font-mono text-slate-400 block uppercase font-semibold">
                  {viewProject.project_code}
                </span>
                <h3 className="text-base font-bold text-slate-900 mt-0.5">{viewProject.title}</h3>
              </div>
              <button
                onClick={() => setViewProject(null)}
                className="p-1.5 text-slate-400 hover:text-slate-700 rounded-lg hover:bg-slate-100"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-xs text-slate-600 leading-relaxed">
              {viewProject.description || 'No description provided.'}
            </p>

            <div className="grid grid-cols-2 gap-3 text-xs bg-slate-50 p-3.5 rounded-xl border border-slate-200">
              <div>
                <span className="text-slate-500 block text-[10px]">Target Village:</span>
                <strong className="text-slate-900">{viewProject.village_name} ({viewProject.taluka_name})</strong>
              </div>
              <div>
                <span className="text-slate-500 block text-[10px]">Sector:</span>
                <strong className="text-blue-700">{viewProject.sector}</strong>
              </div>
              <div>
                <span className="text-slate-500 block text-[10px]">Estimated Cost:</span>
                <strong className="text-emerald-700 font-mono">₹{Number(viewProject.estimated_cost).toLocaleString('en-IN')}</strong>
              </div>
              <div>
                <span className="text-slate-500 block text-[10px]">Beneficiaries:</span>
                <strong className="text-slate-900 font-mono">{viewProject.beneficiaries_count?.toLocaleString()} citizens</strong>
              </div>
              <div>
                <span className="text-slate-500 block text-[10px]">Priority Level:</span>
                <strong className="text-amber-700">Level {viewProject.priority || 3} of 5</strong>
              </div>
              <div>
                <span className="text-slate-500 block text-[10px]">Impact Rating:</span>
                <strong className="text-blue-700 font-mono">{viewProject.expected_impact}/100</strong>
              </div>
              <div>
                <span className="text-slate-500 block text-[10px]">Status:</span>
                <span className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-semibold border ${STATUS_COLORS[viewProject.status] || ''}`}>
                  {viewProject.status}
                </span>
              </div>
              <div>
                <span className="text-slate-500 block text-[10px]">Optimization Eligibility:</span>
                <strong className={viewProject.is_eligible ? 'text-emerald-700' : 'text-rose-700'}>
                  {viewProject.is_eligible ? 'Eligible' : 'Ineligible'}
                </strong>
              </div>
            </div>

            <div className="flex justify-end pt-2">
              <button
                onClick={() => setViewProject(null)}
                className="px-4 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-medium"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {deleteCandidate && (
        <div className="fixed inset-0 z-[1000] bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-2xl max-w-sm w-full p-5 space-y-4">
            <div className="w-10 h-10 rounded-full bg-rose-50 border border-rose-200 flex items-center justify-center text-rose-600 mx-auto">
              <AlertTriangle className="w-5 h-5" />
            </div>
            <div className="text-center space-y-1">
              <h3 className="text-sm font-bold text-slate-900">Delete Project?</h3>
              <p className="text-xs text-slate-500 leading-relaxed">
                Are you sure you want to delete <strong className="text-slate-800">'{deleteCandidate.title}'</strong> (#{deleteCandidate.id})? This will permanently remove it from the database.
              </p>
            </div>
            <div className="flex justify-center gap-2 pt-2">
              <button
                onClick={() => setDeleteCandidate(null)}
                className="px-4 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-medium transition"
              >
                Cancel
              </button>
              <button
                onClick={confirmDelete}
                disabled={deleting}
                className="px-4 py-2 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold transition disabled:opacity-50"
              >
                {deleting ? 'Deleting...' : 'Yes, Delete Project'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
