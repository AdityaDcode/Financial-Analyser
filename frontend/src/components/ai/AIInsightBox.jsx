import React from 'react';
import { FiTrendingUp, FiAlertOctagon, FiStar, FiFileText } from 'react-icons/fi';
import Card from '../ui/Card';

const AIInsightBox = ({ analysisResult }) => {
  if (!analysisResult) return null;

  // AI Analyzer service returns data structures. Let's look for structured arrays or fall back to parsing paragraphs.
  const {
    strategic_findings = [],
    key_metrics = [],
    red_flags = [],
    summary = '',
    raw_response = ''
  } = analysisResult;

  // Simple Markdown-style clean text parser
  const renderFormattedParagraphs = (text) => {
    if (!text) return null;
    return text.split('\n\n').map((p, idx) => {
      // Clean headers
      if (p.startsWith('###')) {
        return <h4 key={idx} className="text-sm font-bold text-zinc-200 mt-4 mb-2 font-mono">{p.replace('###', '').trim()}</h4>;
      }
      return (
        <p key={idx} className="text-zinc-300 text-sm leading-relaxed mb-3">
          {p}
        </p>
      );
    });
  };

  return (
    <div className="space-y-6">
      
      {/* Overview/Summary Panel */}
      {summary && (
        <Card variant="glass" className="p-6 border-l-4 border-l-violet-500">
          <div className="flex items-center space-x-2.5 mb-3">
            <FiFileText className="w-5 h-5 text-violet-400" />
            <h4 className="text-sm font-semibold uppercase tracking-wider font-mono text-zinc-200">
              Executive AI Summary
            </h4>
          </div>
          <div className="text-zinc-300 text-sm leading-relaxed">
            {renderFormattedParagraphs(summary)}
          </div>
        </Card>
      )}

      {/* Strategic Observations */}
      {strategic_findings && strategic_findings.length > 0 && (
        <Card variant="default" className="p-6 border-t border-zinc-800">
          <div className="flex items-center space-x-2.5 mb-4">
            <FiStar className="w-5 h-5 text-amber-400" />
            <h4 className="text-sm font-semibold uppercase tracking-wider font-mono text-zinc-100">
              Strategic Findings & Developments
            </h4>
          </div>
          <ul className="space-y-3.5">
            {strategic_findings.map((item, idx) => (
              <li key={idx} className="flex items-start text-sm text-zinc-300">
                <span className="w-1.5 h-1.5 rounded-full bg-violet-400 mt-2 mr-3 flex-shrink-0" />
                <span className="leading-relaxed">{item}</span>
              </li>
            ))}
          </ul>
        </Card>
      )}

      {/* Key Findings / Financial Performance */}
      {key_metrics && key_metrics.length > 0 && (
        <Card variant="default" className="p-6 border-t border-zinc-800">
          <div className="flex items-center space-x-2.5 mb-4">
            <FiTrendingUp className="w-5 h-5 text-emerald-400" />
            <h4 className="text-sm font-semibold uppercase tracking-wider font-mono text-zinc-100">
              Key Metrics & Financial Performance
            </h4>
          </div>
          <ul className="space-y-3.5">
            {key_metrics.map((item, idx) => (
              <li key={idx} className="flex items-start text-sm text-zinc-300">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 mt-2 mr-3 flex-shrink-0" />
                <span className="leading-relaxed">{item}</span>
              </li>
            ))}
          </ul>
        </Card>
      )}

      {/* Risk Assessments & Red Flags */}
      {red_flags && red_flags.length > 0 && (
        <Card variant="default" className="p-6 border-l-4 border-l-rose-500/80 bg-rose-950/5">
          <div className="flex items-center space-x-2.5 mb-4">
            <FiAlertOctagon className="w-5 h-5 text-rose-400" />
            <h4 className="text-sm font-semibold uppercase tracking-wider font-mono text-zinc-100">
              Risk Assessments & Material Red Flags
            </h4>
          </div>
          <ul className="space-y-3.5">
            {red_flags.map((item, idx) => (
              <li key={idx} className="flex items-start text-sm text-zinc-300">
                <span className="w-1.5 h-1.5 rounded-full bg-rose-400 mt-2 mr-3 flex-shrink-0" />
                <span className="leading-relaxed font-sans">{item}</span>
              </li>
            ))}
          </ul>
        </Card>
      )}

      {/* Fallback to raw response if no fields match but response exists */}
      {!summary && !strategic_findings.length && !key_metrics.length && !red_flags.length && raw_response && (
        <Card variant="default" className="p-6">
          <div className="flex items-center space-x-2.5 mb-4 border-b border-zinc-800 pb-2">
            <FiFileText className="w-5 h-5 text-violet-400" />
            <h4 className="text-sm font-semibold uppercase tracking-wider font-mono text-zinc-100">
              Gemini Comprehensive Intelligence Analysis
            </h4>
          </div>
          <div className="prose-custom whitespace-pre-wrap">
            {renderFormattedParagraphs(raw_response)}
          </div>
        </Card>
      )}

    </div>
  );
};

export default AIInsightBox;
