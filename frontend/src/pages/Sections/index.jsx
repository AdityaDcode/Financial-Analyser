import React, { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useWorkspace } from '../../context/WorkspaceContext';
import { FiGrid, FiUpload, FiFolderPlus, FiCompass, FiDatabase } from 'react-icons/fi';
import SectionCard from '../../components/cards/SectionCard';
import Button from '../../components/ui/Button';
import Modal from '../../components/ui/Modal';
import LocalUpload from '../../components/upload/LocalUpload';
import DiscoveryUpload from '../../components/upload/DiscoveryUpload';

const Sections = () => {
  const navigate = useNavigate();
  const { company, year } = useParams();
  const { workspaceSections } = useWorkspace();

  const [isOpenUpload, setIsOpenUpload] = useState(false);
  const [tabType, setTabType] = useState('discovery'); // 'local' | 'discovery'

  const handleRedirectionToAnalysis = (sectionId) => {
    navigate(`/workspace/${company}/${year}/analysis?section=${sectionId}`);
  };

  return (
    <div className="space-y-6">
      
      {/* Header Info */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between border-b border-zinc-900 pb-4 space-y-3 sm:space-y-0">
        <div className="flex flex-col space-y-1.5">
          <div className="flex items-center space-x-2">
            <FiGrid className="w-5 h-5 text-violet-400" />
            <h2 className="text-lg font-semibold text-zinc-100 font-sans">
              Classified Document Chapters
            </h2>
          </div>
          <p className="text-xs text-zinc-500 font-mono">
            SECTOR-BY-SECTOR DISCLOSURE ANALYSIS MAP
          </p>
        </div>
        
        {/* Top-Right Upload trigger */}
        <Button
          variant="primary"
          size="sm"
          onClick={() => setIsOpenUpload(true)}
          icon={FiUpload}
          className="font-mono text-xs tracking-wider"
        >
          Upload Report
        </Button>
      </div>

      {/* Grid of Chapters */}
      {workspaceSections.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {workspaceSections.map((sec, idx) => (
            <SectionCard
              key={idx}
              sectionData={sec}
              onAnalyze={handleRedirectionToAnalysis}
            />
          ))}
        </div>
      ) : (
        <div className="flex flex-col items-center justify-center py-20 text-center border border-dashed border-zinc-800 rounded-2xl bg-zinc-900/10">
          <FiDatabase className="w-10 h-10 text-zinc-650 mb-3" />
          <h4 className="text-zinc-300 font-semibold text-sm">
            No Workspace Report Classified Yet
          </h4>
          <p className="text-zinc-500 text-xs max-w-sm mt-1 mb-6 leading-relaxed">
            There are no classified chapters to display. Please click below to upload a corporate annual report PDF or search for public tickers online.
          </p>
          <Button
            variant="glass"
            size="sm"
            onClick={() => setIsOpenUpload(true)}
            icon={FiUpload}
          >
            Upload Your First Report
          </Button>
        </div>
      )}

      {/* Upload/Index Dialogue Modal */}
      <Modal
        isOpen={isOpenUpload}
        onClose={() => setIsOpenUpload(false)}
        title="Index Corporate Annual Report"
        size="lg"
      >
        <div className="flex flex-col space-y-4">
          <div className="flex border-b border-zinc-800">
            <button
              onClick={() => setTabType('discovery')}
              className={`pb-2 px-4 text-sm font-medium transition-all relative ${
                tabType === 'discovery' ? 'text-zinc-100' : 'text-zinc-500 hover:text-zinc-300'
              }`}
            >
              Web Discovery
              {tabType === 'discovery' && (
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-violet-400" />
              )}
            </button>
            <button
              onClick={() => setTabType('local')}
              className={`pb-2 px-4 text-sm font-medium transition-all relative ${
                tabType === 'local' ? 'text-zinc-100' : 'text-zinc-500 hover:text-zinc-300'
              }`}
            >
              Local PDF Ingestion
              {tabType === 'local' && (
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-violet-400" />
              )}
            </button>
          </div>

          <div className="py-2">
            {tabType === 'discovery' ? (
              <DiscoveryUpload onSuccess={() => setIsOpenUpload(false)} />
            ) : (
              <LocalUpload onSuccess={() => setIsOpenUpload(false)} />
            )}
          </div>
        </div>
      </Modal>

    </div>
  );
};

export default Sections;
