import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import Sidebar from './components/Sidebar';
import VillageModal from './components/VillageModal';
import { logoutUser, getAuthMe } from './services/api';

// 15 Complete Pages
import LoginPage from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import VillagesPage from './pages/VillagesPage';
import VillageDetailPage from './pages/VillageDetailPage';
import PopulationAnalyticsPage from './pages/PopulationAnalyticsPage';
import AmenitiesPage from './pages/AmenitiesPage';
import CitizenComplaintsPage from './pages/CitizenComplaintsPage';
import PriorityAnalysisPage from './pages/PriorityAnalysisPage';
import ExplainabilityPage from './pages/ExplainabilityPage';
import GisHotspotsPage from './pages/GisHotspotsPage';
import ProjectsPage from './pages/ProjectsPage';
import BudgetOptimizerPage from './pages/BudgetOptimizerPage';
import ScenarioSimulatorPage from './pages/ScenarioSimulatorPage';
import ReportsPage from './pages/ReportsPage';
import SettingsPage from './pages/SettingsPage';

export default function App() {
  const [activeTab, setActiveTab] = useState(() => localStorage.getItem('nagpur_token') ? 'dashboard' : 'login');
  const [selectedVillage, setSelectedVillage] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [currentUser, setCurrentUser] = useState(() => {
    try {
      const saved = localStorage.getItem('nagpur_user');
      if (saved) return JSON.parse(saved);
    } catch (e) {
      // ignore
    }
    return null;
  });

  useEffect(() => {
    const token = localStorage.getItem('nagpur_token');
    if (token) {
      getAuthMe()
        .then((res) => {
          if (res.data) setCurrentUser(res.data);
        })
        .catch(() => {
          // Token expired or invalid
          localStorage.removeItem('nagpur_token');
          localStorage.removeItem('nagpur_user');
          localStorage.removeItem('nagpur_permissions');
          setCurrentUser(null);
          setActiveTab('login');
        });
    } else {
      setCurrentUser(null);
      setActiveTab('login');
    }
  }, []);

  const handleLogout = async () => {
    try {
      await logoutUser();
    } catch (err) {
      console.warn('Logout notification error:', err);
    } finally {
      localStorage.removeItem('nagpur_token');
      localStorage.removeItem('nagpur_user');
      localStorage.removeItem('nagpur_permissions');
      setCurrentUser(null);
      setActiveTab('login');
    }
  };

  const handleOpenShap = (village) => {
    setSelectedVillage(village);
    setActiveTab('explainability');
  };

  const handleOpenSim = (village) => {
    setSelectedVillage(village);
    setActiveTab('simulation');
  };

  const handleSelectVillageAndDetail = (village) => {
    setSelectedVillage(village);
    setActiveTab('village-detail');
  };

  const handleLoginSuccess = (user) => {
    setCurrentUser(user);
    setActiveTab('dashboard');
  };

  return (
    <div className="min-h-screen overflow-x-hidden bg-slate-50 text-slate-800 flex flex-col font-sans selection:bg-blue-600 selection:text-white">
      {/* Top Administrative Header */}
      <Navbar
        onToggleSidebar={() => setSidebarOpen(!sidebarOpen)}
        activeTab={activeTab}
        currentUser={currentUser}
        onLogout={handleLogout}
      />

      <div className="flex-1 flex overflow-hidden">
        {/* Navigation Sidebar Drawer */}
        {currentUser && (
          <Sidebar
            activeTab={activeTab}
            setActiveTab={setActiveTab}
            isOpen={sidebarOpen}
            onClose={() => setSidebarOpen(false)}
          />
        )}

        {/* Main Content Workspace */}
        <main className="min-w-0 flex-1 overflow-y-auto p-4 sm:p-6 md:p-8 bg-slate-50">
          <div className="max-w-7xl mx-auto pb-12">
            {/* 1. Login Page */}
            {activeTab === 'login' && (
              <LoginPage
                onLoginSuccess={handleLoginSuccess}
                setActiveTab={setActiveTab}
              />
            )}

            {/* 2. Main Executive Dashboard */}
            {activeTab === 'dashboard' && (
              <DashboardPage
                setActiveTab={setActiveTab}
                setSelectedVillage={setSelectedVillage}
              />
            )}

            {/* 3. Village Directory */}
            {activeTab === 'villages' && (
              <VillagesPage
                setSelectedVillage={setSelectedVillage}
                setActiveTab={setActiveTab}
              />
            )}

            {/* 4. Village Details Deep Dive */}
            {activeTab === 'village-detail' && (
              <VillageDetailPage
                village={selectedVillage}
                onBack={() => setActiveTab('villages')}
                onOpenShap={handleOpenShap}
                onOpenSim={handleOpenSim}
              />
            )}

            {/* 5. Population Analytics */}
            {activeTab === 'population-analytics' && (
              <PopulationAnalyticsPage />
            )}

            {/* 6. Village Amenities */}
            {activeTab === 'amenities' && (
              <AmenitiesPage />
            )}

            {/* 7. Complaints Management (DistilBERT) */}
            {activeTab === 'complaints' && (
              <CitizenComplaintsPage selectedVillage={selectedVillage} />
            )}

            {/* 8. AI Priority Analysis (XGBoost) */}
            {activeTab === 'prediction' && (
              <PriorityAnalysisPage selectedVillage={selectedVillage} />
            )}

            {/* 9. SHAP Explainability */}
            {activeTab === 'explainability' && (
              <ExplainabilityPage
                selectedVillage={selectedVillage}
                setSelectedVillage={setSelectedVillage}
              />
            )}

            {/* 10. GIS Hotspot Map (DBSCAN) */}
            {activeTab === 'gis' && (
              <GisHotspotsPage
                setSelectedVillage={setSelectedVillage}
                setActiveTab={setActiveTab}
              />
            )}

            {/* 11. Project Management */}
            {activeTab === 'projects' && (
              <ProjectsPage />
            )}

            {/* 12. Budget Optimization (OR-Tools) */}
            {activeTab === 'optimization' && (
              <BudgetOptimizerPage
                setSelectedVillage={setSelectedVillage}
              />
            )}

            {/* 13. What-If Simulator */}
            {activeTab === 'simulation' && (
              <ScenarioSimulatorPage
                selectedVillage={selectedVillage}
              />
            )}

            {/* 14. Reports & Briefings */}
            {activeTab === 'reports' && (
              <ReportsPage selectedVillage={selectedVillage} />
            )}

            {/* 15. System Settings */}
            {activeTab === 'settings' && (
              <SettingsPage currentUser={currentUser} />
            )}
          </div>
        </main>
      </div>

      {/* Global Village Inspector Modal */}
      <VillageModal
        village={selectedVillage}
        onClose={() => setSelectedVillage(null)}
        onOpenShap={handleOpenShap}
        onOpenSim={handleOpenSim}
      />
    </div>
  );
}
