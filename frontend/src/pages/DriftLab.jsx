import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { FlaskConical, Play, Activity, Terminal, ShieldAlert, Sparkles, BrainCircuit } from 'lucide-react';
import API from '../utils/api';
import { useDriftJob } from '../context/DriftJobContext';
import { formatSimilarity, formatScore, formatContradiction } from '../utils/formatters';

export default function DriftLab() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const [formData, setFormData] = useState({
    query: 'Show me how to refund',
    baseline_provider: 'GROQ',
    baseline_model: 'llama-3.3-70b-versatile',
    baseline_prompt: 'v1',
    candidate_provider: 'GROQ',
    candidate_model: 'llama-3.1-8b-instant',
    candidate_prompt: 'v2'
  });

  const { pendingDriftJob, clearPendingDriftJob } = useDriftJob();
  const [isPreFilled, setIsPreFilled] = useState(false);
  const [capturedResponse, setCapturedResponse] = useState(null);
  const [sourceTraceId, setSourceTraceId] = useState(null);

  useEffect(() => {
    if (pendingDriftJob) {
      setFormData(prev => ({
        ...prev,
        query: pendingDriftJob.query || prev.query,
        baseline_provider: pendingDriftJob.baseline_provider || prev.baseline_provider,
        baseline_model: pendingDriftJob.baseline_model || prev.baseline_model,
        baseline_prompt: pendingDriftJob.baseline_prompt || prev.baseline_prompt,
      }));
      setCapturedResponse(pendingDriftJob.baseline_response);
      setSourceTraceId(pendingDriftJob.trace_id);
      setIsPreFilled(true);
      clearPendingDriftJob();
    }
  }, [pendingDriftJob, clearPendingDriftJob]);

  const handleChange = (e) => {
    setFormData(prev => ({ ...prev, [e.target.name]: e.target.value }));
  };

  const handleRunExperiment = async () => {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const payload = { ...formData };
      if (isPreFilled && capturedResponse) {
        payload.baseline_response = capturedResponse;
      }
      if (sourceTraceId) {
        payload.source_trace_id = sourceTraceId;
      }
      const response = await API.post('/run-experiment', payload);
      setResult(response.data);
    } catch (err) {
      console.error(err);
      setError('Failed to run experiment. Ensure backend is running and valid configuration is used.');
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    if (status === 'LOW_DRIFT') return 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20';
    if (status === 'MEDIUM_DRIFT') return 'bg-amber-500/10 text-amber-400 border-amber-500/20';
    if (status === 'AMBIGUOUS_DRIFT') return 'bg-fuchsia-500/10 text-fuchsia-400 border-fuchsia-500/20';
    return 'bg-rose-500/10 text-rose-400 border-rose-500/20';
  };

  const getRootCauseBadge = (cause) => {
    switch(cause) {
      case 'MODEL DRIFT': return 'bg-rose-500/10 text-rose-400 border-rose-500/20';
      case 'PROMPT DRIFT': return 'bg-amber-500/10 text-amber-400 border-amber-500/20';
      case 'COMBINED DRIFT': return 'bg-purple-500/10 text-purple-400 border-purple-500/20';
      default: return 'bg-indigo-500/10 text-indigo-400 border-indigo-500/20';
    }
  };

  return (
    <div className="space-y-8 pb-12">
      <div>
        <h1 className="text-4xl font-black tracking-tight text-white flex items-center gap-3">
          <FlaskConical className="w-8 h-8 text-cyan-400" />
          Drift Experiment Lab
        </h1>
        <p className="text-slate-400 mt-2 text-sm font-medium">
          Intentionally compare two model configurations to observe behavioral drift in real time.
        </p>
      </div>

      {isPreFilled && (
        <div className="prefill-banner">
          This experiment is pre-filled from a live session trace. The baseline response is already captured.
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        
        {/* Left Panel: Form */}
        <div className="lg:col-span-5 space-y-6">
          <div className="glass-card-strong rounded-3xl p-6 border border-white/10 space-y-6">
            
            {/* Query */}
            <div>
              <label className="block text-[10px] text-slate-400 font-black uppercase tracking-widest mb-2">Query</label>
              <textarea 
                name="query"
                value={formData.query}
                onChange={handleChange}
                rows={3}
                disabled={isPreFilled}
                className={`w-full bg-black/20 border border-white/10 rounded-xl px-4 py-3 text-sm text-white font-medium focus:outline-none focus:border-cyan-500/50 transition-colors resize-none ${isPreFilled ? 'field-locked' : ''}`}
              />
            </div>

            <div className="h-px bg-white/10 w-full" />

            {/* Baseline Configuration */}
            <div className="space-y-4">
              <div className="flex items-center gap-2 mb-2">
                <BrainCircuit className="w-4 h-4 text-slate-400" />
                <h3 className="text-sm font-bold text-white uppercase tracking-wider">Baseline</h3>
              </div>
              <div>
                <label className="block text-[10px] text-slate-500 font-black uppercase tracking-widest mb-2">Provider</label>
                <select name="baseline_provider" disabled={isPreFilled} value={formData.baseline_provider} onChange={handleChange} className={`w-full bg-black/20 border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white font-bold focus:outline-none focus:border-cyan-500/50 appearance-none ${isPreFilled ? 'field-locked' : ''}`}>
                  <option value="GROQ">Groq</option>
                  <option value="ANTHROPIC">Anthropic</option>
                  <option value="OPENAI">OpenAI</option>
                  <option value="GEMINI">Google Gemini</option>
                </select>
              </div>
              <div>
                <label className="block text-[10px] text-slate-500 font-black uppercase tracking-widest mb-2">Model</label>
                <select name="baseline_model" disabled={isPreFilled} value={formData.baseline_model} onChange={handleChange} className={`w-full bg-black/20 border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white font-bold focus:outline-none focus:border-cyan-500/50 appearance-none ${isPreFilled ? 'field-locked' : ''}`}>
                  <option value="llama-3.3-70b-versatile">Llama 3.3 70B</option>
                  <option value="llama-3.1-8b-instant">Llama 3.1 8B</option>
                  <option value="claude-3-haiku-20240307">Claude 3 Haiku</option>
                  <option value="gpt-4o-mini">GPT-4o Mini</option>
                </select>
              </div>
              <div>
                <label className="block text-[10px] text-slate-500 font-black uppercase tracking-widest mb-2">Prompt Version</label>
                <input name="baseline_prompt" disabled={isPreFilled} value={formData.baseline_prompt} onChange={handleChange} className={`w-full bg-black/20 border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white font-bold focus:outline-none focus:border-cyan-500/50 ${isPreFilled ? 'field-locked' : ''}`} />
              </div>

              {isPreFilled && capturedResponse && (
                <div className="mt-4">
                  <div className="captured-response-label">Captured from Live Session</div>
                  <div className="text-sm text-slate-300 font-medium leading-relaxed bg-black/20 p-4 rounded-xl border border-white/5 max-h-32 overflow-y-auto whitespace-pre-wrap mt-2">
                    {capturedResponse}
                  </div>
                </div>
              )}
            </div>

            <div className="h-px bg-white/10 w-full" />

            {/* Candidate Configuration */}
            <div className="space-y-4">
              <div className="flex items-center gap-2 mb-2">
                <Sparkles className="w-4 h-4 text-emerald-400" />
                <h3 className="text-sm font-bold text-white uppercase tracking-wider">Candidate</h3>
              </div>
              <div>
                <label className="block text-[10px] text-slate-500 font-black uppercase tracking-widest mb-2">Provider</label>
                <select name="candidate_provider" value={formData.candidate_provider} onChange={handleChange} className="w-full bg-black/20 border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white font-bold focus:outline-none focus:border-emerald-500/50 appearance-none">
                  <option value="GROQ">Groq</option>
                  <option value="ANTHROPIC">Anthropic</option>
                  <option value="OPENAI">OpenAI</option>
                  <option value="GEMINI">Google Gemini</option>
                </select>
              </div>
              <div>
                <label className="block text-[10px] text-slate-500 font-black uppercase tracking-widest mb-2">Model</label>
                <select name="candidate_model" value={formData.candidate_model} onChange={handleChange} className="w-full bg-black/20 border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white font-bold focus:outline-none focus:border-emerald-500/50 appearance-none">
                  <option value="llama-3.3-70b-versatile">Llama 3.3 70B</option>
                  <option value="llama-3.1-8b-instant">Llama 3.1 8B</option>
                  <option value="claude-3-haiku-20240307">Claude 3 Haiku</option>
                  <option value="gpt-4o-mini">GPT-4o Mini</option>
                </select>
              </div>
              <div>
                <label className="block text-[10px] text-slate-500 font-black uppercase tracking-widest mb-2">Prompt Version</label>
                <input name="candidate_prompt" value={formData.candidate_prompt} onChange={handleChange} className="w-full bg-black/20 border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white font-bold focus:outline-none focus:border-emerald-500/50" />
              </div>
            </div>

            <button 
              onClick={handleRunExperiment}
              disabled={loading}
              className="w-full mt-4 bg-gradient-to-r from-cyan-500 to-indigo-500 hover:from-cyan-400 hover:to-indigo-400 text-white font-black text-sm uppercase tracking-widest py-4 rounded-xl flex items-center justify-center gap-2 transition-all disabled:opacity-50 disabled:cursor-not-allowed shadow-lg shadow-cyan-500/20"
            >
              {loading ? (
                <>
                  <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Running...
                </>
              ) : (
                <>
                  <Play className="w-5 h-5" fill="currentColor" />
                  Run Experiment
                </>
              )}
            </button>
            {error && <p className="text-rose-400 text-xs font-bold text-center mt-2">{error}</p>}
          </div>
        </div>

        {/* Right Panel: Results */}
        <div className="lg:col-span-7">
          <AnimatePresence mode="wait">
            {!result ? (
              <motion.div 
                key="empty"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="h-full min-h-[500px] glass-card-strong rounded-3xl border border-white/10 flex flex-col items-center justify-center text-center p-12"
              >
                <FlaskConical className="w-16 h-16 text-white/20 mb-6" />
                <h2 className="text-xl font-black text-white mb-2">No Experiment Run</h2>
                <p className="text-slate-400 font-medium max-w-sm">Configure your baseline and candidate models on the left to see drift analysis in real time.</p>
              </motion.div>
            ) : (
              <motion.div 
                key="results"
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className="space-y-6"
              >
                {/* Metrics Header */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="glass-card-strong rounded-2xl p-5 border border-white/10">
                    <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest mb-1">Status</p>
                    <span className={`px-3 py-1 rounded-lg text-xs font-black uppercase tracking-widest border inline-block mt-1 ${getStatusBadge(result.status)}`}>
                      {result.status.replace('_', ' ')}
                    </span>
                  </div>
                  <div className="glass-card-strong rounded-2xl p-5 border border-white/10 relative overflow-hidden">
                    <div className="absolute inset-0 bg-gradient-to-br from-cyan-500/10 to-indigo-500/10"></div>
                    <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest mb-1 relative z-10">Behavioral Drift</p>
                    <p className={`text-2xl font-black relative z-10 ${result.drift_score > 20 ? 'text-rose-400 drop-shadow-[0_0_8px_rgba(251,113,133,0.4)]' : 'text-emerald-400 drop-shadow-[0_0_8px_rgba(52,211,153,0.4)]'}`}>
                      {formatScore(result.drift_score)}
                    </p>
                  </div>
                  <div className="glass-card-strong rounded-2xl p-5 border border-white/10 relative overflow-hidden">
                    <div className="absolute inset-0 bg-gradient-to-br from-purple-500/10 to-pink-500/10"></div>
                    <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest mb-1 relative z-10">Configuration Drift</p>
                    <p className={`text-2xl font-black relative z-10 ${result.configuration_drift_score > 20 ? 'text-amber-400 drop-shadow-[0_0_8px_rgba(251,191,36,0.4)]' : 'text-emerald-400 drop-shadow-[0_0_8px_rgba(52,211,153,0.4)]'}`}>
                      {formatScore(result.configuration_drift_score)}
                    </p>
                  </div>
                  <div className="glass-card-strong rounded-2xl p-5 border border-white/10">
                    <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest mb-1">Incident</p>
                    {result.incident_id ? (
                      <div className="flex items-center gap-1 mt-1 text-rose-400">
                        <ShieldAlert className="w-4 h-4" />
                        <span className="font-black text-sm">{result.incident_id}</span>
                      </div>
                    ) : (
                      <p className="text-sm font-bold text-slate-400 mt-1">None</p>
                    )}
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                  <div className="glass-card-strong rounded-2xl p-4 border border-white/5">
                    <p className="text-[9px] text-slate-500 font-black uppercase tracking-widest mb-1">Embedding Sim (Cosine)</p>
                    <p className="text-xl font-bold text-slate-300">{formatSimilarity(result.similarity)}</p>
                  </div>
                  <div className="glass-card-strong rounded-2xl p-4 border border-white/5">
                    <p className="text-[9px] text-slate-500 font-black uppercase tracking-widest mb-1">Max Contradiction (DeBERTa)</p>
                    <p className="text-xl font-bold text-slate-300">{formatContradiction(result.max_contradiction || result.contradiction_score)}</p>
                  </div>
                  <div className="glass-card-strong rounded-2xl p-4 border border-white/5">
                    <p className="text-[9px] text-slate-500 font-black uppercase tracking-widest mb-1">Mean Contradiction</p>
                    <p className="text-xl font-bold text-slate-300">{formatContradiction(result.mean_contradiction || result.contradiction_score)}</p>
                  </div>
                  <div className="glass-card-strong rounded-2xl p-4 border border-white/5">
                    <p className="text-[9px] text-slate-500 font-black uppercase tracking-widest mb-1">Judge Score (Llama-70B)</p>
                    <p className="text-xl font-bold text-slate-300">{formatScore(result.judge_score)}</p>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                  <div className="glass-card-strong rounded-2xl p-4 border border-white/5 col-span-1 md:col-span-2">
                    <p className="text-[9px] text-slate-500 font-black uppercase tracking-widest mb-1">Judge Model Used</p>
                    <p className="text-sm font-bold text-slate-300">
                      {result.judge_model === null 
                        ? "Unavailable" 
                        : (result.judge_model === undefined 
                            ? "Not Assigned" 
                            : `${result.judge_provider || ''} ${result.judge_model}`.trim() || "Unavailable")}
                    </p>
                  </div>
                  <div className="glass-card-strong rounded-2xl p-4 border border-white/5">
                    <p className="text-[9px] text-slate-500 font-black uppercase tracking-widest mb-1">Disagreement Score</p>
                    <p className="text-xl font-bold text-slate-300">
                      {typeof result.disagreement_score === 'number' && Number.isFinite(result.disagreement_score) 
                        ? formatScore(result.disagreement_score) 
                        : "—"}
                    </p>
                  </div>
                  <div className="glass-card-strong rounded-2xl p-4 border border-white/5">
                    <p className="text-[9px] text-slate-500 font-black uppercase tracking-widest mb-1">Chunk Count</p>
                    <p className="text-xl font-bold text-slate-300">{result.chunk_count || 1}</p>
                  </div>
                </div>

                {/* Responses */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="glass-inner rounded-2xl p-6 border border-white/5 space-y-4">
                    <p className="text-[10px] text-slate-400 font-black uppercase tracking-widest pb-3 border-b border-white/10">Baseline Response ({result.baseline_response.split(' ').length} words)</p>
                    <div className="text-sm text-slate-300 font-medium leading-relaxed bg-black/20 p-4 rounded-xl border border-white/5 max-h-64 overflow-y-auto whitespace-pre-wrap">
                      {result.baseline_response}
                    </div>
                  </div>
                  <div className="glass-inner rounded-2xl p-6 border border-white/5 space-y-4">
                    <p className="text-[10px] text-slate-400 font-black uppercase tracking-widest pb-3 border-b border-white/10">Candidate Response ({result.candidate_response.split(' ').length} words)</p>
                    <div className="text-sm text-slate-300 font-medium leading-relaxed bg-black/20 p-4 rounded-xl border border-white/5 max-h-64 overflow-y-auto whitespace-pre-wrap">
                      {result.candidate_response}
                    </div>
                  </div>
                </div>

                {/* Root Cause Analysis Widget */}
                <div className="bg-black/40 rounded-3xl p-6 border border-indigo-500/20 shadow-inner relative overflow-hidden">
                  <div className="absolute inset-0 bg-gradient-to-b from-indigo-500/10 to-transparent"></div>
                  <div className="relative z-10 flex items-center justify-between mb-6 border-b border-white/10 pb-4">
                    <div className="flex items-center gap-2">
                      <Terminal className="w-5 h-5 text-indigo-400" />
                      <p className="text-sm text-slate-300 font-black uppercase tracking-widest">Root Cause Engine</p>
                    </div>
                    <span className={`px-3 py-1 rounded-xl text-[10px] font-black uppercase tracking-widest border ${getRootCauseBadge(result.root_cause)} shadow-inner`}>
                      {result.root_cause}
                    </span>
                  </div>
                  
                  <div className="relative z-10 grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="space-y-4">
                      <div className="flex justify-between items-center bg-black/20 px-4 py-3 rounded-xl border border-white/5">
                        <span className="text-xs font-bold text-slate-400 uppercase">Engine Confidence</span>
                        <span className="text-sm font-black text-emerald-400">{result.confidence}%</span>
                      </div>
                      
                      <div className="space-y-3">
                        <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest">Top Contributing Factors</p>
                        <ul className="space-y-3">
                          {result.evidence && result.evidence.map((ev, i) => {
                            const match = typeof ev === 'string' ? ev.match(/(.*) → (\d+)%/) : null;
                            if (match) {
                              const factor = match[1];
                              const percentage = match[2];
                              return (
                                <li key={i} className="flex flex-col gap-1.5">
                                  <div className="flex justify-between text-xs font-bold text-slate-300">
                                    <span>{factor}</span>
                                    <span>{percentage}%</span>
                                  </div>
                                  <div className="w-full bg-white/5 rounded-full h-1.5 overflow-hidden">
                                    <motion.div 
                                      className="bg-indigo-500 h-full rounded-full"
                                      initial={{ width: 0 }}
                                      animate={{ width: `${percentage}%` }}
                                      transition={{ duration: 1, ease: "easeOut" }}
                                    />
                                  </div>
                                </li>
                              );
                            } else {
                              return (
                                <li key={i} className="text-xs font-medium text-slate-300 flex items-start gap-2 bg-white/5 p-3 rounded-xl border border-white/5">
                                  <div className="w-1.5 h-1.5 rounded-full bg-indigo-500 mt-1 shrink-0" />
                                  {ev}
                                </li>
                              );
                            }
                          })}
                        </ul>
                      </div>
                    </div>
                    
                    <div className="glass-card-strong rounded-2xl p-5 border border-emerald-500/20 relative overflow-hidden h-full">
                      <div className="absolute inset-0 bg-gradient-to-b from-emerald-500/5 to-transparent"></div>
                      <div className="relative z-10">
                        <p className="text-[10px] text-emerald-500 font-black uppercase tracking-widest mb-3">AI Recommendation</p>
                        <p className="text-sm font-bold text-slate-200 leading-relaxed">
                          {result.recommendation || "No specific recommendation generated."}
                        </p>
                      </div>
                    </div>
                  </div>
                </div>

              </motion.div>
            )}
          </AnimatePresence>
        </div>

      </div>
    </div>
  );
}
