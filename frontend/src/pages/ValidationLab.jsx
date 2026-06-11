import React, { useState, useEffect, useRef } from 'react';
import { Beaker, Download, Settings, Loader2, FileText, AlertTriangle, CheckCircle } from 'lucide-react';
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip as RechartsTooltip, Legend } from 'recharts';
import html2canvas from 'html2canvas';
import jsPDF from 'jspdf';
import { formatScore, formatCI } from '../utils/formatters';

const PROVIDERS = {
  GROQ: ['llama-3.3-70b-versatile', 'llama-3.1-8b-instant', 'mixtral-8x7b-32768'],
  OPENAI: ['gpt-4o', 'gpt-4-turbo', 'gpt-3.5-turbo'],
  ANTHROPIC: ['claude-3-5-sonnet-latest', 'claude-3-opus-20240229'],
  GEMINI: ['gemini-2.0-flash', 'gemini-1.5-pro'],
  OLLAMA: ['llama3', 'mistral', 'gemma']
};

const COLORS = ['#6366f1', '#ec4899', '#f59e0b', '#10b981', '#8b5cf6'];

export default function ValidationLab() {
  const [dataset, setDataset] = useState('lmsys/chatbot_arena_conversations');
  const [sampleSize, setSampleSize] = useState(100);
  const [baselineProv, setBaselineProv] = useState('GROQ');
  const [baselineMod, setBaselineMod] = useState('llama-3.3-70b-versatile');
  const [candProv, setCandProv] = useState('GROQ');
  const [candMod, setCandMod] = useState('llama-3.1-8b-instant');
  
  const [activeRunId, setActiveRunId] = useState(null);
  const [runData, setRunData] = useState(null);
  const [isPolling, setIsPolling] = useState(false);
  const reportRef = useRef(null);

  const startValidation = async () => {
    try {
      const res = await fetch('http://127.0.0.1:8000/validation/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          dataset,
          sample_size: Number(sampleSize),
          baseline_provider: baselineProv,
          baseline_model: baselineMod,
          candidate_provider: candProv,
          candidate_model: candMod
        })
      });
      const data = await res.json();
      setActiveRunId(data.validation_id);
      setIsPolling(true);
    } catch (err) {
      console.error(err);
      alert('Failed to start validation run.');
    }
  };

  useEffect(() => {
    const fetchHistory = async () => {
      try {
        const res = await fetch('http://127.0.0.1:8000/validation/history');
        const data = await res.json();
        if (data.runs && data.runs.length > 0) {
          const latestRun = data.runs[0];
          // Instead of fully populating from history, just trigger a poll to get full run data (including clusters, CI, etc.)
          setActiveRunId(latestRun.id);
          setIsPolling(true); // Treat it like it's polling so it fetches the full details
        }
      } catch (err) {
        console.error("Failed to load validation history:", err);
      }
    };
    fetchHistory();
  }, []);

  useEffect(() => {
    let interval;
    if (isPolling && activeRunId) {
      interval = setInterval(async () => {
        try {
          const res = await fetch(`http://127.0.0.1:8000/validation/${activeRunId}`);
          const data = await res.json();
          setRunData(data);
          
          if (data.status === 'COMPLETED' || data.status === 'FAILED') {
            setIsPolling(false);
          }
        } catch (e) {
          console.error(e);
        }
      }, 3000);
    }
    return () => clearInterval(interval);
  }, [isPolling, activeRunId]);

  const exportPDF = async () => {
    if (!reportRef.current) return;
    const canvas = await html2canvas(reportRef.current, { scale: 2 });
    const imgData = canvas.toDataURL('image/png');
    const pdf = new jsPDF('p', 'mm', 'a4');
    const pdfWidth = pdf.internal.pageSize.getWidth();
    const pdfHeight = (canvas.height * pdfWidth) / canvas.width;
    pdf.addImage(imgData, 'PNG', 0, 0, pdfWidth, pdfHeight);
    pdf.save(`DriftGuard_Validation_Report_${activeRunId}.pdf`);
  };

  const getRiskColor = (level) => {
    if(level === 'LOW') return 'text-green-500';
    if(level === 'MEDIUM') return 'text-yellow-500';
    if(level === 'HIGH') return 'text-orange-500';
    return 'text-red-500';
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-slate-800 flex items-center gap-3">
            <Beaker className="w-8 h-8 text-indigo-500" />
            Validation Lab
          </h1>
          <p className="text-slate-500 mt-1.5 text-sm">Empirical proof of DriftGuard on real-world benchmark datasets.</p>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* CONFIGURATION */}
        <div className="xl:col-span-1 space-y-6">
          <div className="glass-card p-6 rounded-2xl">
            <h2 className="text-lg font-bold text-slate-800 mb-4 flex items-center gap-2">
              <Settings className="w-5 h-5 text-slate-400" /> Configuration
            </h2>
            <div className="space-y-4">
              <div>
                <label className="text-sm font-semibold text-slate-500 block mb-1">Dataset</label>
                <select value={dataset} onChange={e => setDataset(e.target.value)} className="w-full bg-white/50 border border-white/40 rounded-xl p-2.5 text-sm">
                  <option value="lmsys/chatbot_arena_conversations">lmsys/chatbot_arena_conversations</option>
                </select>
              </div>
              <div>
                <label className="text-sm font-semibold text-slate-500 block mb-1">Sample Size</label>
                <select value={sampleSize} onChange={e => setSampleSize(e.target.value)} className="w-full bg-white/50 border border-white/40 rounded-xl p-2.5 text-sm">
                  <option value="25">25</option>
                  <option value="50">50</option>
                  <option value="100">100</option>
                  <option value="500">500</option>
                  <option value="1000">1000</option>
                </select>
              </div>
              
              <div className="pt-2 border-t border-slate-200">
                <label className="text-sm font-semibold text-slate-500 block mb-1">Baseline Model</label>
                <div className="flex gap-2">
                  <select value={baselineProv} onChange={e => {setBaselineProv(e.target.value); setBaselineMod(PROVIDERS[e.target.value][0])}} className="w-1/3 bg-white/50 border border-white/40 rounded-xl p-2.5 text-sm">
                    {Object.keys(PROVIDERS).map(p => <option key={p} value={p}>{p}</option>)}
                  </select>
                  <select value={baselineMod} onChange={e => setBaselineMod(e.target.value)} className="w-2/3 bg-white/50 border border-white/40 rounded-xl p-2.5 text-sm">
                    {PROVIDERS[baselineProv].map(m => <option key={m} value={m}>{m}</option>)}
                  </select>
                </div>
              </div>

              <div>
                <label className="text-sm font-semibold text-slate-500 block mb-1">Candidate Model</label>
                <div className="flex gap-2">
                  <select value={candProv} onChange={e => {setCandProv(e.target.value); setCandMod(PROVIDERS[e.target.value][0])}} className="w-1/3 bg-white/50 border border-white/40 rounded-xl p-2.5 text-sm">
                    {Object.keys(PROVIDERS).map(p => <option key={p} value={p}>{p}</option>)}
                  </select>
                  <select value={candMod} onChange={e => setCandMod(e.target.value)} className="w-2/3 bg-white/50 border border-white/40 rounded-xl p-2.5 text-sm">
                    {PROVIDERS[candProv].map(m => <option key={m} value={m}>{m}</option>)}
                  </select>
                </div>
              </div>

              <button 
                onClick={startValidation}
                disabled={isPolling}
                className="w-full bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white p-3 rounded-xl text-sm font-bold transition-all shadow-lg shadow-indigo-500/30 mt-4"
              >
                {isPolling ? 'Running...' : 'Run Validation'}
              </button>
            </div>
          </div>
        </div>

        {/* RESULTS DASHBOARD */}
        <div className="xl:col-span-2">
          {runData && (
            <div className="bg-white rounded-3xl p-8 shadow-xl shadow-slate-200/50" ref={reportRef}>
              <div className="flex justify-between items-start mb-8 border-b border-slate-100 pb-6">
                <div>
                  <h2 className="text-2xl font-black text-slate-800">Validation Report</h2>
                  <p className="text-slate-500 text-sm mt-1">Run ID: {runData.id} • {runData.created_at}</p>
                </div>
                {!isPolling && (
                  <button onClick={exportPDF} className="flex items-center gap-2 bg-slate-100 hover:bg-slate-200 text-slate-700 px-4 py-2 rounded-lg text-sm font-semibold transition-all data-html2canvas-ignore">
                    <Download className="w-4 h-4" /> Export PDF
                  </button>
                )}
              </div>

              {/* Status Bar */}
              <div className="bg-slate-50 rounded-xl p-4 mb-8 flex items-center justify-between border border-slate-100">
                <div className="flex items-center gap-3">
                  {runData.status === 'PENDING' || runData.status === 'RUNNING' ? (
                    <Loader2 className="w-5 h-5 text-indigo-500 animate-spin" />
                  ) : runData.status === 'COMPLETED' ? (
                    <CheckCircle className="w-5 h-5 text-green-500" />
                  ) : (
                    <AlertTriangle className="w-5 h-5 text-red-500" />
                  )}
                  <span className="font-semibold text-slate-700">Status: {runData.status}</span>
                </div>
                <div className="text-sm font-medium text-slate-500">
                  {runData.processed_samples} / {runData.sample_count} Samples • {runData.runtime_seconds?.toFixed(1)}s Runtime
                </div>
              </div>

              {/* Executive Summary */}
              {runData.status === 'COMPLETED' && (
                <>
                  <div className="bg-indigo-50 border border-indigo-100 rounded-2xl p-6 mb-8">
                    <h3 className="font-bold text-indigo-900 mb-2">Executive Summary</h3>
                    <p className="text-indigo-800 text-sm leading-relaxed">
                      DriftGuard detected <strong>{formatScore(runData.mean_drift)}</strong> semantic drift between <strong>{runData.baseline_model}</strong> and <strong>{runData.candidate_model}</strong> across <strong>{runData.processed_samples}</strong> real-world conversations with a 95% confidence interval of <strong>{formatCI(runData.ci_lower, runData.ci_upper)}</strong>.
                    </p>
                  </div>

                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
                    <div className="bg-white border border-slate-100 p-4 rounded-xl shadow-sm md:col-span-2">
                      <p className="text-xs font-semibold text-slate-400 mb-1">Dataset</p>
                      <p className="text-sm font-black text-slate-800">{runData.dataset_name || "lmsys/chatbot_arena_conversations"}</p>
                    </div>
                    <div className="bg-white border border-slate-100 p-4 rounded-xl shadow-sm">
                      <p className="text-xs font-semibold text-slate-400 mb-1">Sample Count</p>
                      <p className="text-2xl font-black text-slate-800">{runData.sample_count}</p>
                    </div>
                    <div className="bg-white border border-slate-100 p-4 rounded-xl shadow-sm">
                      <p className="text-xs font-semibold text-slate-400 mb-1">Mean Drift</p>
                      <p className="text-2xl font-black text-slate-800">{formatScore(runData.mean_drift)}</p>
                    </div>
                    <div className="bg-white border border-slate-100 p-4 rounded-xl shadow-sm">
                      <p className="text-xs font-semibold text-slate-400 mb-1">Incidents</p>
                      <p className="text-2xl font-black text-slate-800">{runData.incident_count}</p>
                    </div>
                    <div className="bg-white border border-slate-100 p-4 rounded-xl shadow-sm">
                      <p className="text-xs font-semibold text-slate-400 mb-1">Cluster Instability</p>
                      <p className="text-2xl font-black text-slate-800">{formatScore(runData.cluster_instability)}</p>
                    </div>
                    <div className="bg-white border border-slate-100 p-4 rounded-xl shadow-sm">
                      <p className="text-xs font-semibold text-slate-400 mb-1">Validation Score</p>
                      <p className="text-2xl font-black text-slate-800">{runData.validation_score?.toFixed(1)}/100</p>
                    </div>
                    <div className="bg-white border border-slate-100 p-4 rounded-xl shadow-sm">
                      <p className="text-xs font-semibold text-slate-400 mb-1">Risk Level</p>
                      <p className={`text-2xl font-black ${getRiskColor(runData.risk_level)}`}>{runData.risk_level}</p>
                    </div>
                    <div className="bg-white border border-slate-100 p-4 rounded-xl shadow-sm md:col-span-4">
                      <p className="text-xs font-semibold text-slate-400 mb-1">Judge Engine Used</p>
                      <p className="text-sm font-bold text-slate-800">
                        {runData.judge_model === null 
                          ? "Unavailable" 
                          : (runData.judge_model === undefined 
                              ? "Not Assigned" 
                              : `${runData.judge_provider || ''} - ${runData.judge_model}`.replace(/^- |- $/g, '') || "Unavailable")}
                      </p>
                    </div>
                  </div>

                  {/* Clusters Chart */}
                  {runData.clusters && runData.clusters.length > 0 && (
                    <div className="border border-slate-100 rounded-xl p-6">
                      <h3 className="font-bold text-slate-800 mb-4">Top Drifting Validation Clusters</h3>
                      <div className="h-64">
                        <ResponsiveContainer width="100%" height="100%">
                          <PieChart>
                            <Pie
                              data={runData.clusters}
                              cx="50%"
                              cy="50%"
                              innerRadius={60}
                              outerRadius={80}
                              paddingAngle={5}
                              dataKey="cluster_size"
                              nameKey="cluster_name"
                            >
                              {runData.clusters.map((entry, index) => (
                                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                              ))}
                            </Pie>
                            <RechartsTooltip />
                            <Legend />
                          </PieChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>
          )}
          {!runData && !isPolling && (
            <div className="flex flex-col items-center justify-center h-full min-h-[400px] border-2 border-dashed border-slate-200 rounded-3xl">
              <FileText className="w-12 h-12 text-slate-300 mb-4" />
              <p className="text-slate-500 font-medium">Select parameters and click "Run Validation" to begin.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
