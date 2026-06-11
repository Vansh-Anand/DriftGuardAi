import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Box, X, Search, Filter, ShieldAlert, Cpu, Activity, Info, FileText, ChevronRight } from 'lucide-react';
import API from '../utils/api';
import { formatSimilarity, formatScore, formatContradiction } from '../utils/formatters';

export default function ExperimentHistory() {
  const [experiments, setExperiments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedExp, setSelectedExp] = useState(null);

  useEffect(() => {
    fetchExperiments();
  }, []);

  const fetchExperiments = async () => {
    try {
      const res = await API.get('/experiments');
      setExperiments(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-4xl font-black tracking-tight text-white flex items-center gap-3">
            <Box className="w-8 h-8 text-cyan-400" />
            Experiment History
          </h1>
          <p className="text-slate-400 mt-2 text-sm font-medium">Review and analyze past drift experiments.</p>
        </div>
      </div>

      {loading ? (
        <div className="flex justify-center items-center h-64 text-slate-400 font-medium">
          Loading experiments...
        </div>
      ) : experiments.length === 0 ? (
        <div className="text-center p-12 glass-card-strong rounded-3xl border border-white/10 text-slate-400">
          No experiments run yet. Go to Drift Lab to run your first experiment.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {experiments.map((exp) => (
            <motion.div
              key={exp.experiment_id}
              whileHover={{ y: -4, scale: 1.01 }}
              onClick={() => setSelectedExp(exp)}
              className="glass-card-strong rounded-3xl border border-white/10 p-5 cursor-pointer relative overflow-hidden group hover:border-cyan-500/50 transition-all"
            >
              <div className="absolute top-0 left-0 w-1 h-full bg-gradient-to-b from-cyan-500 to-indigo-500 opacity-0 group-hover:opacity-100 transition-opacity" />
              
              <div className="flex justify-between items-start mb-4">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-black text-white bg-white/10 px-2 py-1 rounded-lg border border-white/5">
                    {exp.experiment_id}
                  </span>
                  <span className="text-[10px] text-slate-400 uppercase tracking-widest font-bold">
                    {new Date(exp.created_at).toLocaleDateString()}
                  </span>
                </div>
                <div className={`text-[10px] font-black tracking-widest uppercase px-2 py-1 rounded-lg border ${
                  exp.drift_score < 20 ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' :
                  exp.drift_score < 40 ? 'bg-amber-500/10 text-amber-400 border-amber-500/20' :
                  'bg-rose-500/10 text-rose-400 border-rose-500/20'
                }`}>
                  {exp.status.replace('_', ' ')}
                </div>
              </div>

              <div className="mb-4">
                <span className="text-[10px] font-black text-slate-500 uppercase tracking-widest block mb-1">Query</span>
                <p className="text-sm font-medium text-slate-200 line-clamp-2">"{exp.query}"</p>
              </div>

              <div className="mb-4 flex items-center justify-between bg-black/20 p-2 rounded-xl border border-white/5">
                <span className="text-[10px] font-black text-slate-500 uppercase tracking-widest block">Source</span>
                {exp.source_trace_id ? (
                  <a href={`/trace-explorer?trace_id=${exp.source_trace_id}`} className="trace-link" onClick={(e) => e.stopPropagation()}>
                    🔗 {exp.source_trace_id.substring(0, 15)}...
                  </a>
                ) : (
                  <span className="text-xs text-slate-400 font-medium">Manual entry</span>
                )}
              </div>

              <div className="grid grid-cols-2 gap-3 mb-4">
                <div className="glass-inner bg-black/20 p-2.5 rounded-xl border border-white/5">
                  <span className="text-[9px] font-black text-slate-500 uppercase tracking-widest block mb-1">Baseline</span>
                  <p className="text-xs font-semibold text-white truncate" title={exp.baseline_model}>{exp.baseline_model}</p>
                  <p className="text-[10px] text-slate-400 mt-0.5">{exp.baseline_prompt}</p>
                </div>
                <div className="glass-inner bg-black/20 p-2.5 rounded-xl border border-white/5">
                  <span className="text-[9px] font-black text-slate-500 uppercase tracking-widest block mb-1">Candidate</span>
                  <p className="text-xs font-semibold text-white truncate" title={exp.candidate_model}>{exp.candidate_model}</p>
                  <p className="text-[10px] text-slate-400 mt-0.5">{exp.candidate_prompt}</p>
                </div>
              </div>

              <div className="flex items-center justify-between pt-3 border-t border-white/10">
                <div className="flex flex-col">
                  <span className="text-[9px] font-black text-slate-500 uppercase tracking-widest block">Root Cause</span>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-indigo-400">{exp.root_cause ? exp.root_cause.replace('_', ' ') : 'N/A'}</span>
                    {exp.training_mode && exp.training_mode !== 'SYNTHETIC_BOOTSTRAP' && (
                      <span className="w-2 h-2 rounded-full bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.5)]" title={exp.training_mode} />
                    )}
                  </div>
                </div>
                <div className="flex flex-col items-end">
                  <span className="text-[9px] font-black text-slate-500 uppercase tracking-widest block">Drift Score</span>
                  <span className="text-sm font-mono font-bold text-cyan-400">{formatScore(exp.drift_score)}</span>
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      )}

      {/* Experiment Detail Modal */}
      <AnimatePresence>
        {selectedExp && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-[200] flex items-center justify-center p-4 md:p-8 bg-black/60 backdrop-blur-sm"
          >
            <motion.div
              initial={{ scale: 0.95, opacity: 0, y: 20 }}
              animate={{ scale: 1, opacity: 1, y: 0 }}
              exit={{ scale: 0.95, opacity: 0, y: 20 }}
              className="bg-[#0f172a]/90 backdrop-blur-2xl border border-white/10 w-full max-w-5xl max-h-full rounded-[2rem] shadow-2xl flex flex-col overflow-hidden"
            >
              {/* Header */}
              <div className="flex items-center justify-between p-6 border-b border-white/10 bg-white/5">
                <div className="flex items-center gap-4">
                  <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-cyan-500 to-indigo-500 flex items-center justify-center shadow-lg shadow-cyan-500/20">
                    <Box className="w-6 h-6 text-white" />
                  </div>
                  <div>
                    <h2 className="text-xl font-bold text-white flex items-center gap-3">
                      {selectedExp.experiment_id}
                      <span className={`text-[10px] font-black tracking-widest uppercase px-2 py-1 rounded-lg border ${
                        selectedExp.drift_score < 20 ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' :
                        selectedExp.drift_score < 40 ? 'bg-amber-500/10 text-amber-400 border-amber-500/20' :
                        'bg-rose-500/10 text-rose-400 border-rose-500/20'
                      }`}>
                        {selectedExp.status.replace('_', ' ')}
                      </span>
                    </h2>
                    <div className="flex items-center gap-3 mt-2">
                      <p className="text-xs text-slate-400 font-medium">
                        Run Date: {new Date(selectedExp.created_at).toLocaleString()}
                      </p>
                      {selectedExp.training_mode && (
                        <span className={`text-[9px] font-black tracking-widest uppercase px-1.5 py-0.5 rounded border ${
                          selectedExp.training_mode === 'SYNTHETIC_BOOTSTRAP' ? 'bg-amber-500/10 text-amber-400 border-amber-500/30' :
                          selectedExp.training_mode === 'HYBRID' ? 'bg-indigo-500/10 text-indigo-400 border-indigo-500/30' :
                          'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
                        }`}>
                          {selectedExp.training_mode.replace('_', ' ')}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
                <button
                  onClick={() => setSelectedExp(null)}
                  className="p-2 rounded-xl bg-white/5 text-slate-400 hover:text-white hover:bg-rose-500/20 hover:text-rose-400 transition-all"
                >
                  <X className="w-6 h-6" />
                </button>
              </div>

              {/* Body */}
              <div className="flex-1 overflow-y-auto p-6 space-y-6">
                
                {/* Metrics & Meta */}
                <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
                  <div className="glass-inner bg-black/20 rounded-2xl border border-white/5 p-4">
                    <span className="text-[9px] font-black text-slate-500 uppercase tracking-widest block mb-1">Final Drift Score</span>
                    <span className="text-xl font-mono font-bold text-cyan-400">{formatScore(selectedExp.drift_score)}</span>
                  </div>
                  <div className="glass-inner bg-black/20 rounded-2xl border border-white/5 p-4">
                    <span className="text-[9px] font-black text-slate-500 uppercase tracking-widest block mb-1">Similarity</span>
                    <span className="text-xl font-mono font-bold text-indigo-400">{formatSimilarity(selectedExp.similarity)}</span>
                  </div>
                  <div className="glass-card-strong rounded-xl p-4 border border-white/5">
                    <span className="text-[9px] font-black text-slate-500 uppercase tracking-widest block mb-1">Contradiction</span>
                    <span className="text-xl font-mono font-bold text-rose-400">{formatContradiction(selectedExp.contradiction_score || 0)}</span>
                  </div>
                  <div className="glass-inner bg-black/20 rounded-2xl border border-white/5 p-4">
                    <span className="text-[9px] font-black text-slate-500 uppercase tracking-widest block mb-1">Judge Score</span>
                    <span className="text-xl font-mono font-bold text-emerald-400">
                      {typeof selectedExp.judge_score === 'number' && Number.isFinite(selectedExp.judge_score) 
                        ? formatScore(selectedExp.judge_score) 
                        : "N/A"}
                    </span>
                  </div>
                  <div className="glass-inner bg-black/20 rounded-2xl border border-white/5 p-4">
                    <span className="text-[9px] font-black text-slate-500 uppercase tracking-widest block mb-1">Disagreement Score</span>
                    <span className="text-xl font-mono font-bold text-amber-400">
                      {typeof selectedExp.disagreement_score === 'number' && Number.isFinite(selectedExp.disagreement_score) 
                        ? formatScore(selectedExp.disagreement_score) 
                        : "N/A"}
                    </span>
                  </div>
                  <div className="glass-inner bg-black/20 rounded-2xl border border-white/5 p-4">
                    <span className="text-[9px] font-black text-slate-500 uppercase tracking-widest block mb-1">Judge Model Used</span>
                    <span className="text-sm font-bold text-slate-200 mt-1 block">
                      {selectedExp.judge_model === null 
                        ? "Unavailable" 
                        : (selectedExp.judge_model === undefined 
                            ? "Not Assigned" 
                            : `${selectedExp.judge_provider || ''} ${selectedExp.judge_model}`.trim() || "Unavailable")}
                    </span>
                  </div>
                  <div className="glass-inner bg-black/20 rounded-2xl border border-white/5 p-4">
                    <span className="text-[9px] font-black text-slate-500 uppercase tracking-widest block mb-1">Root Cause</span>
                    <span className="text-sm font-bold text-slate-200 mt-1 block">{selectedExp.root_cause ? selectedExp.root_cause.replace('_', ' ') : 'N/A'}</span>
                  </div>
                  <div className="glass-inner bg-black/20 rounded-2xl border border-white/5 p-4">
                    <span className="text-[9px] font-black text-slate-500 uppercase tracking-widest block mb-1">Incident Created</span>
                    <span className="text-sm font-bold text-slate-200 mt-1 block">
                      {selectedExp.incident_id || <span className="text-slate-500 italic">None</span>}
                    </span>
                  </div>
                </div>

                {/* Query */}
                <div>
                  <h3 className="text-[10px] font-black text-slate-500 uppercase tracking-widest mb-2 flex items-center gap-2">
                    <FileText className="w-3 h-3" /> Test Query
                  </h3>
                  <div className="glass-inner bg-white/5 rounded-2xl border border-white/10 p-5">
                    <p className="text-white text-lg font-medium">"{selectedExp.query}"</p>
                  </div>
                </div>

                {/* Responses Compare */}
                <div className="grid md:grid-cols-2 gap-6">
                  {/* Baseline */}
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <h3 className="text-[10px] font-black text-slate-500 uppercase tracking-widest flex items-center gap-2">
                        <Cpu className="w-3 h-3" /> Baseline Response
                      </h3>
                    </div>
                    <div className="glass-inner bg-black/20 rounded-2xl border border-white/5 p-4 h-[300px] flex flex-col">
                      <div className="mb-4 flex flex-wrap gap-2 border-b border-white/10 pb-4">
                        <span className="px-2.5 py-1 rounded-lg bg-indigo-500/20 text-indigo-300 text-xs font-semibold border border-indigo-500/30">
                          {selectedExp.baseline_model}
                        </span>
                        <span className="px-2.5 py-1 rounded-lg bg-white/5 text-slate-300 text-xs font-semibold border border-white/10">
                          {selectedExp.baseline_prompt}
                        </span>
                      </div>
                      <div className="flex-1 overflow-y-auto text-sm text-slate-300 pr-2">
                        {selectedExp.baseline_response || <span className="italic opacity-50">No response available</span>}
                      </div>
                    </div>
                  </div>

                  {/* Candidate */}
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <h3 className="text-[10px] font-black text-slate-500 uppercase tracking-widest flex items-center gap-2">
                        <Cpu className="w-3 h-3 text-cyan-400" /> Candidate Response
                      </h3>
                    </div>
                    <div className="glass-inner bg-black/20 rounded-2xl border border-cyan-500/20 p-4 h-[300px] flex flex-col relative overflow-hidden">
                      <div className="absolute top-0 right-0 w-32 h-32 bg-cyan-500/10 blur-3xl rounded-full" />
                      <div className="mb-4 flex flex-wrap gap-2 border-b border-white/10 pb-4 relative z-10">
                        <span className="px-2.5 py-1 rounded-lg bg-cyan-500/20 text-cyan-300 text-xs font-semibold border border-cyan-500/30">
                          {selectedExp.candidate_model}
                        </span>
                        <span className="px-2.5 py-1 rounded-lg bg-white/5 text-slate-300 text-xs font-semibold border border-white/10">
                          {selectedExp.candidate_prompt}
                        </span>
                      </div>
                      <div className="flex-1 overflow-y-auto text-sm text-slate-300 pr-2 relative z-10">
                        {selectedExp.candidate_response || <span className="italic opacity-50">No response available</span>}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Evidence Log */}
                {selectedExp.evidence && selectedExp.evidence.length > 0 && (
                  <div>
                    <h3 className="text-[10px] font-black text-slate-500 uppercase tracking-widest mb-3 flex items-center gap-2">
                      <Info className="w-3 h-3" /> RCA Evidence Log
                    </h3>
                    <div className="glass-inner bg-black/30 rounded-2xl border border-white/5 p-4">
                      <ul className="space-y-4">
                        {selectedExp.evidence.map((ev, idx) => {
                          const match = typeof ev === 'string' ? ev.match(/(.*) → (\d+)%/) : null;
                          if (match) {
                            const factor = match[1];
                            const percentage = match[2];
                            return (
                              <li key={idx} className="flex flex-col gap-1.5 w-full md:w-1/2">
                                <div className="flex justify-between text-xs font-bold text-slate-300">
                                  <span>{factor}</span>
                                  <span>{percentage}%</span>
                                </div>
                                <div className="w-full bg-white/5 rounded-full h-1.5 overflow-hidden">
                                  <motion.div 
                                    className="bg-cyan-500 h-full rounded-full"
                                    initial={{ width: 0 }}
                                    animate={{ width: `${percentage}%` }}
                                    transition={{ duration: 1, ease: "easeOut" }}
                                  />
                                </div>
                              </li>
                            );
                          } else {
                            return (
                              <li key={idx} className="flex items-start gap-3 text-sm text-slate-300">
                                <ChevronRight className="w-4 h-4 text-cyan-500 mt-0.5 shrink-0" />
                                {ev}
                              </li>
                            );
                          }
                        })}
                      </ul>
                    </div>
                  </div>
                )}
                
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
