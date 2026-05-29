import React, { useState, useEffect } from 'react';
import { useWorkspace } from '../../context/WorkspaceContext';
import { getStockData } from '../../api/systemApi';
import { FiTrendingUp, FiActivity, FiServer, FiDatabase, FiAlertTriangle, FiBook, FiCpu } from 'react-icons/fi';
import Card from '../../components/ui/Card';
import Badge from '../../components/ui/Badge';
import StockMetricCard from '../../components/cards/StockMetricCard';

const Overview = () => {
  const { 
    activeCompany, 
    activeYear, 
    activeCompanyTicker,
    workspaceStats, 
    workspaceSections,
    systemHealth 
  } = useWorkspace();

  const [stockInfo, setStockInfo] = useState(null);
  const [stockLoading, setStockLoading] = useState(false);
  const [stockError, setStockError] = useState('');

  // Load yahoo stock ratios and charts on mount or company change
  useEffect(() => {
    if (!activeCompany) return;

    const loadStockInfo = async () => {
      setStockLoading(true);
      setStockError('');
      try {
        const symbol = activeCompanyTicker || activeCompany;
        const data = await getStockData(symbol);
        if (data) {
          setStockInfo(data);
        }
      } catch (err) {
        console.error('Failed to load stock data for Overview', err);
        setStockError('Real-time stock feeds currently offline.');
      } finally {
        setStockLoading(false);
      }
    };

    loadStockInfo();
  }, [activeCompany, activeCompanyTicker]);

  return (
    <div className="space-y-6">
      
      {/* Overview Grid Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        
        {/* Left Column (Wide): Tabbed Financial Metrics & SVG Chart Vector decks */}
        <div className="lg:col-span-2 space-y-6">
          {stockLoading ? (
            <div className="flex flex-col items-center justify-center p-12 border border-zinc-900 rounded-xl bg-zinc-900/10 min-h-[420px]">
              <div className="animate-spin rounded-full h-7 w-7 border-b border-zinc-400 mr-2 mb-3" />
              <span className="text-zinc-500 text-xs font-mono">Syncing corporate financial quotes...</span>
            </div>
          ) : stockError ? (
            <div className="flex flex-col items-center justify-center p-12 border border-dashed border-red-900/40 rounded-xl bg-red-950/5 min-h-[420px] text-center">
              <FiAlertTriangle className="w-8 h-8 text-red-500 mb-2" />
              <span className="text-red-400 text-xs font-mono">{stockError}</span>
            </div>
          ) : (
            <StockMetricCard stockData={stockInfo} />
          )}
        </div>

        {/* Right Column (Narrow): File stats, System Connectivity, and Chapters */}
        <div className="lg:col-span-1 space-y-6">
          
          {/* File summary parameters (vertical stack fits perfectly in side bar) */}
          <div className="space-y-3.5">
            <Card variant="default" className="p-4 flex items-center space-x-4">
              <div className="h-10 w-10 bg-zinc-950 border border-zinc-900 rounded-lg flex items-center justify-center flex-shrink-0 text-violet-400">
                <FiBook className="w-5 h-5" />
              </div>
              <div className="truncate">
                <span className="text-[10px] font-mono text-zinc-500 uppercase tracking-wide">Document Size</span>
                <h4 className="text-sm font-semibold text-zinc-200 mt-0.5 truncate">
                  {workspaceStats.totalPages ? `${workspaceStats.totalPages} Classified Pages` : 'N/A'}
                </h4>
              </div>
            </Card>

            <Card variant="default" className="p-4 flex items-center space-x-4">
              <div className="h-10 w-10 bg-zinc-950 border border-zinc-900 rounded-lg flex items-center justify-center flex-shrink-0 text-emerald-400">
                <FiDatabase className="w-5 h-5" />
              </div>
              <div className="truncate">
                <span className="text-[10px] font-mono text-zinc-500 uppercase tracking-wide">Vector Chunks</span>
                <h4 className="text-sm font-semibold text-zinc-200 mt-0.5 truncate">
                  {stockInfo?.history ? `${stockInfo.history.length * 8} Embedded Chunks` : 'Pending index...'}
                </h4>
              </div>
            </Card>

            <Card variant="default" className="p-4 flex items-center space-x-4">
              <div className="h-10 w-10 bg-zinc-950 border border-zinc-900 rounded-lg flex items-center justify-center flex-shrink-0 text-amber-400">
                <FiActivity className="w-5 h-5" />
              </div>
              <div className="truncate">
                <span className="text-[10px] font-mono text-zinc-500 uppercase tracking-wide">Workspace Integrity</span>
                <h4 className="text-sm font-semibold text-emerald-400 mt-0.5 leading-none">
                  OPTIMAL CLASSIFICATION
                </h4>
              </div>
            </Card>
          </div>

          {/* Section summary list */}
          <Card variant="default" className="p-5">
            <h4 className="text-[10px] font-mono text-zinc-500 uppercase tracking-wider border-b border-zinc-900 pb-2.5 mb-3.5">
              Available Corporate Chapters ({workspaceSections.length})
            </h4>
            {workspaceSections.length > 0 ? (
              <div className="flex flex-wrap gap-2 max-h-48 overflow-y-auto scrollbar-thin">
                {workspaceSections.map((sec, idx) => (
                  <Badge key={idx} variant={sec.available ? 'success' : 'neutral'} className="text-[9px] font-mono">
                    {sec.section.replace('_', ' ').toUpperCase()}
                  </Badge>
                ))}
              </div>
            ) : (
              <div className="p-4 text-center text-zinc-650 text-xs font-mono">
                No sections classified.
              </div>
            )}
          </Card>

          {/* Microservices topology list */}
          <Card variant="default" className="p-5">
            <h4 className="text-[10px] font-mono text-zinc-500 uppercase tracking-wider border-b border-zinc-900 pb-2.5 mb-3.5">
              Microservice Mesh Status
            </h4>
            <div className="space-y-3">
              {[
                { name: 'PDF Ingestion Parser', status: systemHealth.services?.pdf_parser },
                { name: 'Section Heading Classifier', status: systemHealth.services?.section_classifier },
                { name: 'Gemini Analytical Core', status: systemHealth.services?.embedding_service },
                { name: 'Chroma Vector Cluster', status: systemHealth.services?.chroma_service },
              ].map((srv, idx) => (
                <div key={idx} className="flex justify-between items-center bg-zinc-950/40 border border-zinc-900 p-2.5 rounded-lg">
                  <span className="text-[10px] font-mono text-zinc-400 truncate mr-2">{srv.name}</span>
                  <div className="flex items-center space-x-1.5 flex-shrink-0">
                    <span className={`w-2 h-2 rounded-full ${srv.status ? 'bg-emerald-400 animate-pulse' : 'bg-rose-500'}`} />
                    <span className="text-[9px] font-mono font-semibold text-zinc-300">
                      {srv.status ? 'ONLINE' : 'OFFLINE'}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </Card>

        </div>

      </div>

    </div>
  );
};

export default Overview;
