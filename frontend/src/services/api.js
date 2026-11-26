import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Attach Authorization Bearer token from localStorage to every request if present
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('nagpur_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Authentication & Session
export const loginUser = (credentials) => api.post('/auth/login', credentials);
export const logoutUser = () => api.post('/auth/logout');
export const getAuthMe = () => api.get('/auth/me');
export const changePassword = (data) => api.post('/auth/change-password', data);

// Administrator Endpoints (Phase 12)
export const getAdminUsers = (params) => api.get('/admin/users', { params });
export const createAdminUser = (data) => api.post('/admin/users', data);
export const getAdminUserById = (id) => api.get(`/admin/users/${id}`);
export const updateAdminUser = (id, data) => api.put(`/admin/users/${id}`, data);
export const deleteAdminUser = (id) => api.delete(`/admin/users/${id}`);
export const getDataQuality = () => api.get('/admin/data-quality');
export const getModelEvaluation = () => api.get('/admin/model-evaluation');
export const adminCreateVillage = (data) => api.post('/admin/villages', data);
export const adminUpdateVillage = (id, data) => api.put(`/admin/villages/${id}`, data);
export const adminDeleteVillage = (id) => api.delete(`/admin/villages/${id}`);
export const adminUpdateProject = (id, data) => api.put(`/admin/projects/${id}`, data);
export const adminDeleteProject = (id) => api.delete(`/admin/projects/${id}`);

// Officer Endpoints
export const getOfficerPermissions = () => api.get('/officer/permissions');
export const getOfficerSummary = () => api.get('/officer/dashboard-summary');

// Villages & Demographics
export const getVillages = (params) => api.get('/villages', { params });
export const getVillageById = (id) => api.get(`/villages/${id}`);
export const getVillageDemographics = (id) => api.get(`/villages/${id}/demographics`);
export const getVillageAmenities = (id) => api.get(`/villages/${id}/amenities`);
export const getVillageSummary = (params) => api.get('/villages/summary', { params });
export const getTalukas = () => api.get('/villages/talukas');

// Projects Management
export const getProjects = (params) => api.get('/projects', { params });
export const getProjectById = (id) => api.get(`/projects/${id}`);
export const createProject = (data) => api.post('/projects', data);
export const updateProject = (id, data) => api.put(`/projects/${id}`, data);
export const deleteProject = (id) => api.delete(`/projects/${id}`);
export const updateProjectStatus = (id, status) => api.patch(`/projects/${id}/status`, { status });
export const getProjectStatistics = () => api.get('/projects/statistics');

// Complaints (DistilBERT NLP)
export const getComplaints = (params) => api.get('/complaints', { params });
export const submitComplaint = (data) => api.post('/complaints', data);
export const classifyComplaint = (text, threshold = 0.50) => api.post('/complaints/classify', { text, confidence_threshold: threshold });
export const mlClassifyComplaint = (data) => api.post('/ml/classify', data);
export const overrideComplaint = (id, data) => api.patch(`/complaints/${id}/override`, data);
export const getComplaintMetrics = () => api.get('/complaints/metrics');
export const getComplaintsSummary = () => api.get('/complaints/summary');

// Prediction & XGBoost (POST /api/ml/predict)
export const predictPriority = (data) => api.post('/ml/predict', data);
export const getModelMetrics = () => api.get('/ml/metrics');
export const retrainModel = () => api.post('/ml/retrain');
export const mlPredictPriority = (data) => api.post('/ml/predict', data);
export const mlGetMetrics = () => api.get('/ml/metrics');

// Explainability & SHAP (Phase 8)
export const getVillageShap = (id) => api.get(`/explainability/village/${id}`);
export const getGlobalShap = () => api.get('/explainability/global');
export const getExplanation = (predictionId) => api.get(`/explanations/${predictionId}`);
export const getVillageExplanation = (villageId) => api.get(`/explanations/village/${villageId}`);
export const getGlobalExplanations = () => api.get('/explanations/global');

// Budget Optimization (OR-Tools)
export const runOptimization = (data) => api.post('/optimization/run', data);
export const getOptimizationResultById = (id) => api.get(`/optimization/results/${id}`);
export const getOptimizationResults = (params) => api.get('/optimization/results', { params });
export const getOptimizationSectors = () => api.get('/optimization/sectors');
export const getProjectCatalogue = (params) => api.get('/optimization/catalogue', { params });

// GIS & Hotspots (Phase 9)
export const getHotspots = (params) => api.get('/hotspots', { params });
export const getHotspotById = (clusterId, params) => api.get(`/hotspots/${clusterId}`, { params });
export const getGisHotspots = (params) => api.get('/gis/hotspots', { params });
export const getVillagesGeoJson = (params) => api.get('/gis/geojson', { params });

// Scenarios & What-If Simulator (Phase 10)
export const runScenarioOptimization = (data) => api.post('/scenarios/run', data);
export const compareScenarios = (data) => api.post('/scenarios/compare', data);
export const getScenarios = (params) => api.get('/scenarios', { params });
export const getScenarioById = (id) => api.get(`/scenarios/${id}`);
export const comparePresetScenarios = (params) => api.get('/scenarios/compare/presets', { params });

// Simulation
export const simulateVillage = (data) => api.post('/simulation/village', data);
export const simulatePolicy = (data) => api.post('/simulation/policy', data);

// Reports & Decision-Support Analytics (Phase 11)
export const generateReport = (data) => api.post('/reports/generate', data);
export const getReports = (params) => api.get('/reports', { params });
export const getReportById = (id) => api.get(`/reports/${id}`);
export const getDistrictOverviewReport = () => api.get('/reports/district-overview');
export const getHealth = () => api.get('/health');

export default api;
