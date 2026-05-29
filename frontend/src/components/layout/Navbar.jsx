import React, { useState, useEffect, useRef } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useWorkspace } from '../../context/WorkspaceContext';
import { searchCompanies } from '../../api/systemApi';
import { FiSearch, FiUploadCloud, FiCpu, FiPlus, FiAlertCircle } from 'react-icons/fi';
import Button from '../ui/Button';
import Badge from '../ui/Badge';
import Modal from '../ui/Modal';
import LocalUpload from '../upload/LocalUpload';
import DiscoveryUpload from '../upload/DiscoveryUpload';

const Navbar = () => {
  const navigate = useNavigate();
  const { 
    activeCompany, 
    activeYear, 
    systemHealth,
    setWorkspace 
  } = useWorkspace();

  const [searchQuery, setSearchQuery] = useState('');
  const [suggestions, setSuggestions] = useState([]);
  const [isSearching, setIsSearching] = useState(false);
  const [showDropdown, setShowDropdown] = useState(false);
  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const [uploadTab, setUploadTab] = useState('discovery'); // 'local' | 'discovery'

  const dropdownRef = useRef(null);

  // Handle autocomplete search
  useEffect(() => {
    if (!searchQuery.trim()) {
      setSuggestions([]);
      return;
    }

    const delayDebounce = setTimeout(async () => {
      setIsSearching(true);
      try {
        const data = await searchCompanies(searchQuery);
        if (data && data.suggestions) {
          setSuggestions(data.suggestions);
        }
      } catch (err) {
        console.error('Autocomplete query failed', err);
      } finally {
        setIsSearching(false);
      }
    }, 300);

    return () => clearTimeout(delayDebounce);
  }, [searchQuery]);

  // Click outside listener for search suggestions
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSelectSuggestion = (sug) => {
    // Standard default year for research view is 2024 if not already selected
    const year = activeYear || '2024';
    setWorkspace(sug.symbol, year, sug.symbol);
    setSearchQuery('');
    setSuggestions([]);
    setShowDropdown(false);
    navigate(`/workspace/${sug.symbol}/${year}/overview`);
  };

  return (
    <header className="sticky top-0 z-40 w-full border-b border-zinc-800/80 bg-zinc-950/80 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-6">
        
        {/* Logo */}
        <Link to="/" className="flex items-center space-x-3 group">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-zinc-900 border border-zinc-800 transition-all group-hover:border-zinc-700">
            <FiCpu className="h-5 w-5 text-violet-400" />
          </div>
          <span className="font-sans font-bold tracking-tight text-zinc-100 text-lg group-hover:text-white">
            AERA <span className="text-zinc-500 font-normal">Intelligence</span>
          </span>
        </Link>

        {/* Company Auto Search */}
        <div className="relative flex-1 max-w-md mx-8" ref={dropdownRef}>
          <div className="relative group">
            <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3">
              <FiSearch className="h-4 w-4 text-zinc-400 group-focus-within:text-violet-400" />
            </div>
            <input
              type="text"
              placeholder="Search companies or stocks (e.g. TCS, Reliance)..."
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                setShowDropdown(true);
              }}
              onFocus={() => setShowDropdown(true)}
              className="w-full bg-zinc-900/60 text-zinc-100 placeholder-zinc-500 pl-9 pr-4 py-2 border border-zinc-800 rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-zinc-700 focus:border-zinc-700 transition-all"
            />
          </div>

          {/* Suggestions Dropdown */}
          {showDropdown && (searchQuery.trim().length > 0) && (
            <div className="absolute top-full left-0 right-0 mt-2 rounded-lg border border-zinc-800 bg-zinc-900/95 backdrop-blur-md shadow-xl overflow-hidden z-50">
              {isSearching ? (
                <div className="p-4 text-zinc-400 text-xs text-center flex items-center justify-center">
                  <div className="animate-spin rounded-full h-3 w-3 border-b border-zinc-400 mr-2" />
                  Searching NSE database...
                </div>
              ) : suggestions.length > 0 ? (
                <ul className="max-h-60 overflow-y-auto">
                  {suggestions.map((sug, idx) => (
                    <li key={idx}>
                      <button
                        onClick={() => handleSelectSuggestion(sug)}
                        className="w-full text-left px-4 py-2.5 hover:bg-zinc-800/80 transition-colors flex flex-col border-b border-zinc-800/20 last:border-0"
                      >
                        <span className="text-zinc-200 font-medium text-sm">
                          {sug.info}
                        </span>
                        <span className="text-zinc-500 text-xs mt-0.5">
                          Ticker: {sug.symbol} • Exchange: {sug.exchange}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              ) : (
                <div className="p-4 text-zinc-500 text-xs text-center">
                  No registered companies matching query.
                </div>
              )}
            </div>
          )}
        </div>

        {/* Global CTAs & Health Status */}
        <div className="flex items-center space-x-4">
          {/* Health indicator */}
          <div className="flex items-center space-x-2">
            <span className="relative flex h-2 w-2">
              <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${
                systemHealth.available ? 'bg-emerald-400' : 'bg-red-400'
              }`}></span>
              <span className={`relative inline-flex rounded-full h-2 w-2 ${
                systemHealth.available ? 'bg-emerald-500' : 'bg-red-500'
              }`}></span>
            </span>
            <span className="text-xs text-zinc-500 font-mono hidden sm:inline">
              {systemHealth.available ? 'SYS_ONLINE' : 'SYS_OFFLINE'}
            </span>
          </div>

          {/* Upload Button */}
          <Button 
            variant="primary" 
            size="sm"
            onClick={() => setIsUploadOpen(true)}
            icon={FiUploadCloud}
          >
            Index Report
          </Button>
        </div>

      </div>

      {/* Upload modal */}
      <Modal
        isOpen={isUploadOpen}
        onClose={() => setIsUploadOpen(false)}
        title="Index Corporate Annual Report"
        size="lg"
      >
        <div className="flex flex-col space-y-4">
          <div className="flex border-b border-zinc-800">
            <button
              onClick={() => setUploadTab('discovery')}
              className={`pb-2 px-4 text-sm font-medium transition-all relative ${
                uploadTab === 'discovery' ? 'text-zinc-100' : 'text-zinc-500 hover:text-zinc-300'
              }`}
            >
              Web Discovery
              {uploadTab === 'discovery' && (
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-violet-400" />
              )}
            </button>
            <button
              onClick={() => setUploadTab('local')}
              className={`pb-2 px-4 text-sm font-medium transition-all relative ${
                uploadTab === 'local' ? 'text-zinc-100' : 'text-zinc-500 hover:text-zinc-300'
              }`}
            >
              Local PDF Ingestion
              {uploadTab === 'local' && (
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-violet-400" />
              )}
            </button>
          </div>

          <div className="py-2">
            {uploadTab === 'discovery' ? (
              <DiscoveryUpload onSuccess={() => setIsUploadOpen(false)} />
            ) : (
              <LocalUpload onSuccess={() => setIsUploadOpen(false)} />
            )}
          </div>
        </div>
      </Modal>
    </header>
  );
};

export default Navbar;
