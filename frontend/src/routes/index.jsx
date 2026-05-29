import React from 'react';
import { Routes, Route, Navigate, Outlet } from 'react-router-dom';
import Navbar from '../components/layout/Navbar';
import WorkspaceHeader from '../components/layout/WorkspaceHeader';
import TabNavigation from '../components/layout/TabNavigation';

// Import Pages
import Home from '../pages/Home';
import Search from '../pages/Search';
import Overview from '../pages/Overview';
import Sections from '../pages/Sections';
import Analysis from '../pages/Analysis';
import Chat from '../pages/Chat';
import System from '../pages/System';

// Layout containing persistent top Navbar
const MainLayout = () => {
  return (
    <div className="min-h-screen flex flex-col bg-zinc-950 text-zinc-100 font-sans antialiased">
      <Navbar />
      <div className="flex-1 flex flex-col">
        <Outlet />
      </div>
    </div>
  );
};

import { useParams } from 'react-router-dom';
import { useWorkspace } from '../context/WorkspaceContext';

// Workspace specific layout with dynamic headers and top tab navigations
const WorkspaceLayout = () => {
  const { company, year } = useParams();
  const { activeCompany, activeYear, setWorkspace } = useWorkspace();

  React.useEffect(() => {
    if (company && year && (company !== activeCompany || year !== activeYear)) {
      setWorkspace(company, year, company);
    }
  }, [company, year, activeCompany, activeYear, setWorkspace]);

  return (
    <div className="flex-1 flex flex-col">
      <WorkspaceHeader />
      <TabNavigation />
      <main className="flex-1 max-w-7xl w-full mx-auto px-6 py-6 overflow-hidden">
        <Outlet />
      </main>
    </div>
  );
};

export const AppRoutes = () => {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        {/* Core Entry Pages */}
        <Route path="/" element={<Home />} />
        <Route path="/search" element={<Search />} />
        
        {/* Nested Workspace Research Console */}
        <Route path="/workspace/:company/:year" element={<WorkspaceLayout />}>
          <Route index element={<Navigate to="overview" replace />} />
          <Route path="overview" element={<Overview />} />
          <Route path="sections" element={<Sections />} />
          <Route path="analysis" element={<Analysis />} />
          <Route path="chat" element={<Chat />} />
          <Route path="system" element={<System />} />
        </Route>

        {/* Catch-all Redirect */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
};
