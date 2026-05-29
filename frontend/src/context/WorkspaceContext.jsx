import React, { createContext, useContext, useState, useEffect } from 'react';
import { getVectorStats, getFinancialHealth } from '../api/systemApi';
import { getReportSections } from '../api/reportApi';

const WorkspaceContext = createContext(undefined);

export const WorkspaceProvider = ({ children }) => {
  const [activeCompany, setActiveCompany] = useState(() => {
    return localStorage.getItem('activeCompany') || '';
  });
  const [activeYear, setActiveYear] = useState(() => {
    return localStorage.getItem('activeYear') || '';
  });
  const [activeCompanyTicker, setActiveCompanyTicker] = useState(() => {
    return localStorage.getItem('activeCompanyTicker') || '';
  });
  
  const [indexedCompanies, setIndexedCompanies] = useState([]);
  const [workspaceSections, setWorkspaceSections] = useState([]);
  const [workspaceStats, setWorkspaceStats] = useState({
    totalPages: null,
    totalChunks: null,
    status: 'idle', // 'idle' | 'processing' | 'success' | 'error'
  });
  
  const [systemHealth, setSystemHealth] = useState({
    available: false,
    services: {
      pdf_parser: false,
      section_classifier: false,
      embedding_service: false,
      chroma_service: false,
    }
  });

  // Fetch available indexed reports on mount and when database updates
  const fetchStats = async () => {
    try {
      const data = await getVectorStats();
      if (data && data.available && data.stats) {
        // Collect list of indexed companies from metadata or stats structure
        const list = data.stats.companies || [];
        setIndexedCompanies(list);
      }
    } catch (error) {
      console.error('Failed to load vector storage stats', error);
    }
  };

  const fetchHealth = async () => {
    try {
      const data = await getFinancialHealth();
      if (data && data.available) {
        setSystemHealth({
          available: true,
          services: data.services,
        });
      } else {
        setSystemHealth(prev => ({ ...prev, available: false }));
      }
    } catch (error) {
      setSystemHealth(prev => ({ ...prev, available: false }));
      console.error('Failed to fetch system health', error);
    }
  };

  // Sync workspace details when selected
  const setWorkspace = (company, year, ticker = '') => {
    setActiveCompany(company);
    setActiveYear(year);
    setActiveCompanyTicker(ticker || company);
    
    localStorage.setItem('activeCompany', company);
    localStorage.setItem('activeYear', year);
    localStorage.setItem('activeCompanyTicker', ticker || company);
  };

  const clearWorkspace = () => {
    setActiveCompany('');
    setActiveYear('');
    setActiveCompanyTicker('');
    setWorkspaceSections([]);
    setWorkspaceStats({
      totalPages: null,
      totalChunks: null,
      status: 'idle',
    });
    localStorage.removeItem('activeCompany');
    localStorage.removeItem('activeYear');
    localStorage.removeItem('activeCompanyTicker');
  };

  // Dynamically load active report sections and pages
  const loadWorkspaceDetails = async () => {
    if (!activeCompany || !activeYear) return;
    
    try {
      setWorkspaceStats(prev => ({ ...prev, status: 'loading' }));
      const response = await getReportSections(activeCompany, activeYear);
      if (response && response.available) {
        setWorkspaceSections(response.sections || []);
        // Determine total pages/chunks by checking actual section arrays
        const totalPagesList = new Set();
        response.sections.forEach(s => {
          if (s.pages) {
            s.pages.forEach(p => totalPagesList.add(p));
          }
        });
        
        setWorkspaceStats({
          totalPages: totalPagesList.size > 0 ? totalPagesList.size : null,
          totalChunks: null, // Total chunks can be queried via system monitor page
          status: 'success',
        });
      } else {
        setWorkspaceStats(prev => ({ ...prev, status: 'error' }));
      }
    } catch (err) {
      console.error('Error loading workspace sections', err);
      setWorkspaceStats(prev => ({ ...prev, status: 'error' }));
    }
  };

  useEffect(() => {
    fetchStats();
    fetchHealth();
    
    // Poll health check every 30 seconds
    const interval = setInterval(fetchHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    loadWorkspaceDetails();
  }, [activeCompany, activeYear]);

  return (
    <WorkspaceContext.Provider
      value={{
        activeCompany,
        activeYear,
        activeCompanyTicker,
        indexedCompanies,
        workspaceSections,
        workspaceStats,
        systemHealth,
        setWorkspace,
        clearWorkspace,
        refreshStats: fetchStats,
        refreshHealth: fetchHealth,
        loadWorkspaceDetails,
        setWorkspaceStats,
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
};

export const useWorkspace = () => {
  const context = useContext(WorkspaceContext);
  if (context === undefined) {
    throw new Error('useWorkspace must be used within a WorkspaceProvider');
  }
  return context;
};
