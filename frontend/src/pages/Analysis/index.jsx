import React, { useState, useEffect } from 'react';
import { useSearchParams, useParams } from 'react-router-dom';
import { useWorkspace } from '../../context/WorkspaceContext';
import { getAvailableSections, analyzeSection } from '../../api/analysisApi';
import { FiSliders, FiCpu, FiCheck, FiLoader, FiBookOpen } from 'react-icons/fi';
import Card from '../../components/ui/Card';
import Button from '../../components/ui/Button';
import Badge from '../../components/ui/Badge';
import AIInsightBox from '../../components/ai/AIInsightBox';
import { formatSectionTitle } from '../../components/cards/SectionCard';

const Analysis = () => {
  const { company, year } = useParams();
  const { workspaceSections } = useWorkspace();
  const [searchParams, setSearchParams] = useSearchParams();
  
  const [availableList, setAvailableList] = useState([]);
  const [selectedSection, setSelectedSection] = useState('');
  const [analysisCache, setAnalysisCache] = useState({}); // { sectionId: data }
  
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  // Read query params on mount or param updates
  useEffect(() => {
    const loadAvailables = async () => {
      try {
        const response = await getAvailableSections();
        if (response && (response.success || response.available)) {
          setAvailableList(response.sections || []);
          
          // Select default section if query param exists or fallback to first
          const querySec = searchParams.get('section');
          if (querySec && response.sections.includes(querySec)) {
            setSelectedSection(querySec);
          } else if (response.sections.length > 0) {
            setSelectedSection(response.sections[0]);
          }
        }
      } catch (err) {
        console.error('Failed fetching available sections', err);
      }
    };
    
    loadAvailables();
  }, [searchParams]);

  // Run or retrieve cached section analysis
  const handleRunAnalysis = async (secId) => {
    if (!secId || !company || !year) return;
    
    setSelectedSection(secId);
    setSearchParams({ section: secId });
    setErrorMsg('');

    if (analysisCache[secId]) {
      return;
    }

    setLoading(true);
    try {
      const response = await analyzeSection(company, year, secId);
      if (response) {
        setAnalysisCache(prev => ({
          ...prev,
          [secId]: response
        }));
      } else {
        setErrorMsg('Database failed to deliver AI insights for this section.');
      }
    } catch (err) {
      console.error('AI section analysis failed', err);
      setErrorMsg(err.response?.data?.error || err.message || 'Pipeline error running AI agent.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (selectedSection) {
      handleRunAnalysis(selectedSection);
    }
  }, [selectedSection]);

  const activeAnalysis = analysisCache[selectedSection] || null;

  return (
    <div className="space-y-6">
      
      {/* Header Info */}
      <div className="flex flex-col space-y-1.5 border-b border-zinc-900 pb-4">
        <div className="flex items-center space-x-2">
          <FiSliders className="w-5 h-5 text-violet-400" />
          <h2 className="text-lg font-semibold text-zinc-100 font-sans">
            AI Section Intelligence
          </h2>
        </div>
        <p className="text-xs text-zinc-500 font-mono">
          GEMINI COGNITIVE FINANCIAL ENGINE
        </p>
      </div>

      {/* Workspace Dual Pane */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 items-start">
        
        {/* Left Side: Chapter list selector */}
        <div className="lg:col-span-1 space-y-3">
          <span className="text-[10px] font-mono text-zinc-500 uppercase tracking-wider block mb-1">
            Classified Sections
          </span>
          <div className="space-y-2">
            {availableList.map((secId) => {
              // Check if classified in this specific report
              const reportSec = workspaceSections.find(ws => ws.section === secId);
              const isClassified = reportSec ? reportSec.available : false;
              const isSelected = selectedSection === secId;

              return (
                <button
                  key={secId}
                  disabled={!isClassified && !loading}
                  onClick={() => handleRunAnalysis(secId)}
                  className={`w-full text-left p-3 rounded-lg border text-xs font-mono transition-all flex items-center justify-between group ${
                    isSelected
                      ? 'bg-zinc-900 text-zinc-100 border-zinc-800 font-semibold shadow-sm'
                      : isClassified
                        ? 'bg-transparent text-zinc-400 border-zinc-900/60 hover:bg-zinc-900/40 hover:text-zinc-200'
                        : 'bg-transparent text-zinc-600 border-transparent cursor-not-allowed opacity-50'
                  }`}
                >
                  <span className="truncate pr-2">{formatSectionTitle(secId)}</span>
                  {isSelected ? (
                    loading ? (
                      <FiLoader className="w-3.5 h-3.5 text-violet-400 animate-spin flex-shrink-0" />
                    ) : (
                      <FiCheck className="w-3.5 h-3.5 text-violet-400 flex-shrink-0" />
                    )
                  ) : isClassified ? (
                    <div className="w-1.5 h-1.5 rounded-full bg-zinc-700 group-hover:bg-violet-400/80 transition-colors flex-shrink-0" />
                  ) : null}
                </button>
              );
            })}
          </div>
        </div>

        {/* Right Side: Analytical Output */}
        <div className="lg:col-span-3 min-h-[400px]">
          {loading && !activeAnalysis ? (
            <div className="flex flex-col items-center justify-center py-24 text-center border border-zinc-900 rounded-2xl bg-zinc-900/10 min-h-[400px]">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-zinc-900 border border-zinc-800 mb-4">
                <FiCpu className="h-6 w-6 text-violet-400 animate-spin" />
              </div>
              <h4 className="text-zinc-200 font-semibold text-sm">
                Generative AI Agent Assembling Insights
              </h4>
              <p className="text-zinc-500 text-xs max-w-sm mt-1 leading-relaxed">
                Loading classified section details, synthesizing textual summaries, computing fiscal ratios, and drafting red flag assessments. This takes about 10-15 seconds.
              </p>
            </div>
          ) : errorMsg ? (
            <div className="flex flex-col items-center justify-center py-20 text-center border border-dashed border-red-900/40 rounded-2xl bg-red-950/5 min-h-[400px]">
              <FiBookOpen className="w-8 h-8 text-red-500 mb-3" />
              <span className="text-red-400 text-sm font-mono font-medium">Intelligence Synthesis Failed</span>
              <p className="text-zinc-500 text-xs max-w-xs mt-1.5 leading-relaxed">
                {errorMsg}
              </p>
              <Button
                variant="glass"
                size="sm"
                className="mt-4"
                onClick={() => handleRunAnalysis(selectedSection)}
              >
                Retry Analysis Run
              </Button>
            </div>
          ) : activeAnalysis ? (
            <AIInsightBox analysisResult={activeAnalysis} />
          ) : (
            <div className="flex flex-col items-center justify-center py-24 text-center border border-zinc-900 rounded-2xl bg-zinc-900/5 min-h-[400px]">
              <FiSliders className="w-8 h-8 text-zinc-700 mb-2" />
              <span className="text-zinc-500 text-xs font-mono">Select a section to run AI analytics</span>
            </div>
          )}
        </div>

      </div>

    </div>
  );
};

export default Analysis;
