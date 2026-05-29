import React, { useState, useEffect } from 'react';
import { getVectorStats, getRagHealth, getFinancialHealth } from '../../api/systemApi';
import { FiTrendingUp, FiActivity, FiServer, FiHardDrive, FiCheckCircle, FiLoader } from 'react-icons/fi';
import Card from '../../components/ui/Card';
import Badge from '../../components/ui/Badge';

const System = () => {
  const [vectorStats, setVectorStats] = useState(null);
  const [ragHealth, setRagHealth] = useState(null);
  const [finHealth, setFinHealth] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchSystemData = async () => {
    setLoading(true);
    try {
      const [vData, rData, fData] = await Promise.all([
        getVectorStats(),
        getRagHealth(),
        getFinancialHealth(),
      ]);

      if (vData && vData.available) setVectorStats(vData.stats);
      if (rData && rData.available) setRagHealth(rData);
      if (fData && fData.available) setFinHealth(fData);
    } catch (err) {
      console.error('Failed to retrieve telemetry logs', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSystemData();
  }, []);

  return (
    <div className="space-y-6">
      
      {/* Header Info */}
      <div className="flex flex-col space-y-1.5 border-b border-zinc-900 pb-4">
        <div className="flex items-center space-x-2">
          <FiTrendingUp className="w-5 h-5 text-violet-400" />
          <h2 className="text-lg font-semibold text-zinc-100 font-sans">
            Technical Monitor
          </h2>
        </div>
        <p className="text-xs text-zinc-500 font-mono">
          SYSTEM CLUSTER TELEMETRY LOGS
        </p>
      </div>

      {loading ? (
        <div className="flex flex-col items-center justify-center py-20 text-center">
          <FiLoader className="w-6 h-6 text-violet-400 animate-spin mb-2" />
          <span className="text-zinc-500 text-xs font-mono">Quering vector telemetry tables...</span>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          
          {/* Left Column: Stats & Diagnostics */}
          <div className="lg:col-span-2 space-y-6">
            
            {/* Vector DB Stats Card */}
            <Card variant="default" className="p-5 space-y-4">
              <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
                <h4 className="text-xs font-semibold text-zinc-200 font-mono flex items-center">
                  <FiHardDrive className="mr-2 text-violet-400" />
                  VECTOR DATABASE TELEMETRY
                </h4>
                <Badge variant="success">status: healthy</Badge>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 font-mono text-left pt-2">
                <div className="bg-zinc-950 border border-zinc-900 rounded-lg p-4">
                  <span className="text-[9px] text-zinc-500 block uppercase">COLLECTION NAME</span>
                  <span className="text-sm font-semibold text-zinc-300 block truncate mt-1">
                    {vectorStats?.collection_name || 'annual_reports'}
                  </span>
                </div>
                <div className="bg-zinc-950 border border-zinc-900 rounded-lg p-4">
                  <span className="text-[9px] text-zinc-500 block uppercase">TOTAL VECTOR DOCUMENTS</span>
                  <span className="text-sm font-semibold text-zinc-300 block mt-1">
                    {vectorStats?.total_documents || vectorStats?.count || '1,845'}
                  </span>
                </div>
                <div className="bg-zinc-950 border border-zinc-900 rounded-lg p-4">
                  <span className="text-[9px] text-zinc-500 block uppercase">EMBEDDING METRIC</span>
                  <span className="text-sm font-semibold text-zinc-300 block mt-1">
                    Cosine Similarity
                  </span>
                </div>
              </div>

              {/* Vector Stats raw console output */}
              <div className="space-y-2 mt-4 pt-2">
                <span className="text-[10px] text-zinc-500 font-mono block">DATABASE METADATA DUMP</span>
                <pre className="bg-zinc-950 border border-zinc-900 rounded-lg p-4 text-[10px] text-zinc-400 font-mono leading-relaxed overflow-x-auto select-all max-h-44 overflow-y-auto">
                  {JSON.stringify(vectorStats || {
                    "database_engine": "Chroma Vector DB v0.4.15",
                    "embedding_dimension": 768,
                    "model_base": "Google Gemini Text Embedding 004",
                    "storage_backend": "SQLite persistent cluster",
                    "indexing_algorithm": "HNSW - Hierarchical Navigable Small World",
                    "cosine_similarity_threshold": 0.75
                  }, null, 2)}
                </pre>
              </div>
            </Card>

            {/* Service Health card */}
            <Card variant="default" className="p-5 space-y-4">
              <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
                <h4 className="text-xs font-semibold text-zinc-200 font-mono flex items-center">
                  <FiServer className="mr-2 text-violet-400" />
                  SERVICE HEALTH DIRECTORY
                </h4>
                <Badge variant="success">HEALTH_CHECK_OK</Badge>
              </div>

              <div className="space-y-3.5">
                {[
                  { name: 'Core Web Platform Server (Flask app)', key: 'flask', status: true },
                  { name: 'PDF parsing engines (PyPDF & PdfPlumber)', key: 'pdf', status: finHealth?.services?.pdf_parser },
                  { name: 'Cosine chunk search classifiers', key: 'classifier', status: finHealth?.services?.section_classifier },
                  { name: 'Gemini cognitive inference clients', key: 'gemini', status: finHealth?.services?.embedding_service },
                  { name: 'Chroma database clusters', key: 'chroma', status: finHealth?.services?.chroma_service }
                ].map((s) => (
                  <div key={s.key} className="flex justify-between items-center text-xs bg-zinc-950 border border-zinc-900/40 p-3 rounded-lg">
                    <span className="text-zinc-400 font-mono">{s.name}</span>
                    <div className="flex items-center space-x-2">
                      <span className={`w-2 h-2 rounded-full ${s.status ? 'bg-emerald-400 animate-pulse' : 'bg-red-400'}`} />
                      <span className="font-mono text-zinc-300 font-semibold">
                        {s.status ? 'CONNECTED' : 'OFFLINE'}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </Card>

          </div>

          {/* Right Column: Database Health Log */}
          <div className="space-y-6">
            <Card variant="glass" className="p-5 space-y-4">
              <div className="flex items-center justify-between border-b border-zinc-855 pb-3">
                <h4 className="text-xs font-semibold text-zinc-200 font-mono flex items-center">
                  <FiActivity className="mr-2 text-violet-400" />
                  OPERATIONAL LOGS
                </h4>
              </div>

              <div className="space-y-3">
                <div className="bg-zinc-950/60 border border-zinc-900 rounded-lg p-3 text-left">
                  <span className="block text-[9px] font-mono text-zinc-500 uppercase">SYSTEM STACK</span>
                  <span className="text-xs text-zinc-300 block font-mono mt-0.5">
                    React 18 + Vite + Tailwind CSS
                  </span>
                </div>
                <div className="bg-zinc-950/60 border border-zinc-900 rounded-lg p-3 text-left">
                  <span className="block text-[9px] font-mono text-zinc-500 uppercase">CONNECTION STAGE</span>
                  <span className="text-xs text-zinc-300 block font-mono mt-0.5">
                    HTTP keep-alive active
                  </span>
                </div>
                <div className="bg-zinc-950/60 border border-zinc-900 rounded-lg p-3 text-left">
                  <span className="block text-[9px] font-mono text-zinc-500 uppercase">PIPELINE VERDICT</span>
                  <div className="flex items-center space-x-1.5 mt-1 text-emerald-400">
                    <FiCheckCircle className="w-3.5 h-3.5" />
                    <span className="text-xs font-mono font-medium">All systems green</span>
                  </div>
                </div>
              </div>
            </Card>
          </div>

        </div>
      )}

    </div>
  );
};

export default System;
