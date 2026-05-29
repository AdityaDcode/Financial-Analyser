import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useWorkspace } from '../../context/WorkspaceContext';
import { FiTrendingUp, FiCpu, FiMessageSquare, FiGlobe, FiFolderPlus, FiCompass } from 'react-icons/fi';
import Card from '../../components/ui/Card';
import Button from '../../components/ui/Button';
import LocalUpload from '../../components/upload/LocalUpload';
import DiscoveryUpload from '../../components/upload/DiscoveryUpload';
import Modal from '../../components/ui/Modal';

const Home = () => {
  const navigate = useNavigate();
  const { indexedCompanies } = useWorkspace();
  const [isOpenUpload, setIsOpenUpload] = useState(false);
  const [tabType, setTabType] = useState('discovery'); // 'local' | 'discovery'

  const handleOpenIngestion = (type) => {
    setTabType(type);
    setIsOpenUpload(true);
  };

  return (
    <div className="flex-1 flex flex-col justify-center items-center py-12 md:py-20 px-6">
      
      {/* Hero Section */}
      <div className="text-center max-w-3xl space-y-6 mb-16">
        <div className="inline-flex items-center space-x-2 bg-violet-950/30 text-violet-400 border border-violet-900/40 px-3 py-1 rounded-full text-xs font-mono">
          <FiCpu className="w-3.5 h-3.5" />
          <span>POWERED BY GEMINI PRO & CHROMADB</span>
        </div>
        
        <h1 className="text-4xl md:text-6xl font-extrabold tracking-tight text-white leading-tight">
          AI-Powered <span className="text-gradient">Annual Report</span> Intelligence
        </h1>
        
        <p className="text-zinc-400 text-base md:text-lg max-w-xl mx-auto leading-relaxed">
          Vectorize public and private corporate annual reports. Classify core chapters, run deep structural summaries, and chat with data via semantic RAG.
        </p>

        {/* Home CTAs */}
        <div className="flex flex-col sm:flex-row items-center justify-center space-y-3 sm:space-y-0 sm:space-x-4 pt-4">
          <Button
            variant="primary"
            size="lg"
            onClick={() => handleOpenIngestion('discovery')}
            icon={FiCompass}
            className="w-full sm:w-auto font-mono text-sm tracking-wide"
          >
            Auto-Discover Public Stock
          </Button>
          <Button
            variant="glass"
            size="lg"
            onClick={() => handleOpenIngestion('local')}
            icon={FiFolderPlus}
            className="w-full sm:w-auto font-mono text-sm tracking-wide"
          >
            Upload Local PDF File
          </Button>
        </div>
      </div>

      {/* Feature Highlighting Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 max-w-5xl w-full border-t border-zinc-900 pt-16">
        
        <Card variant="default" className="p-6 space-y-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-zinc-950 border border-zinc-900">
            <FiGlobe className="h-5 w-5 text-violet-400" />
          </div>
          <h3 className="text-base font-bold text-zinc-100 font-sans">
            Auto-Discovery Crawler
          </h3>
          <p className="text-zinc-500 text-xs leading-relaxed font-sans">
            Specify a stock name or ticker code. Our indexing service auto-searches public records, fetches, downloads, and processes documents instantly.
          </p>
        </Card>

        <Card variant="default" className="p-6 space-y-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-zinc-950 border border-zinc-900">
            <FiCpu className="h-5 w-5 text-emerald-400" />
          </div>
          <h3 className="text-base font-bold text-zinc-100 font-sans">
            ML Heading Classification
          </h3>
          <p className="text-zinc-500 text-xs leading-relaxed font-sans">
            Automatically splits massive corporate filings into clean thematic headings: MD&A, Segment performance, Risks, Liabilities, and Notes.
          </p>
        </Card>

        <Card variant="default" className="p-6 space-y-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-zinc-950 border border-zinc-900">
            <FiMessageSquare className="h-5 w-5 text-amber-400" />
          </div>
          <h3 className="text-base font-bold text-zinc-100 font-sans">
            Contextual RAG Chat
          </h3>
          <p className="text-zinc-500 text-xs leading-relaxed font-sans">
            Ask complex valuation questions. AI responds with precise text snippets, page numbers, and cosine similarity rankings directly from ChromaDB.
          </p>
        </Card>

      </div>

      {/* Upload/Index Dialogue */}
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
              Web Discovery Discovery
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

export default Home;
