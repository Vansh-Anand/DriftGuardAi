import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { AlertTriangle, Activity, ArrowLeft, Terminal, ShieldAlert } from 'lucide-react';
import API from '../utils/api';
import { formatSimilarity, formatScore, formatCI } from '../utils/formatters';

export default function DriftReports() {
  const [incidents, setIncidents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedIncidentId, setSelectedIncidentId] = useState(null);
  const [incidentDetail, setIncidentDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  useEffect(() => {
    if (!selectedIncidentId) {
      fetchIncidents();
    } else {
      fetchIncidentDetail(selectedIncidentId);
    }
  }, [selectedIncidentId]);

  const fetchIncidents = async () => {
    setLoading(true);
    try {
      const response = await API.get('/incidents');
      setIncidents(response.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const fetchIncidentDetail = async (id) => {
    setDetailLoading(true);
    try {
      const response = await API.get(`/incidents/${id}`);
      setIncidentDetail(response.data);
    } catch (err) {
      console.error(err);
    } finally {
      setDetailLoading(false);
    }
  };

  const getRootCauseBadge = (cause) => {
    switch(cause) {
      case 'MODEL DRIFT': return 'bg-rose-500/10 text-rose-400 border-rose-500/20';
      case 'PROMPT DRIFT': return 'bg-amber-500/10 text-amber-400 border-amber-500/20';
      case 'COMBINED DRIFT': return 'bg-purple-500/10 text-purple-400 border-purple-500/20';
      default: return 'bg-indigo-500/10 text-indigo-400 border-indigo-500/20';
    }
  };

  const container = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1
      }
    }
  };

  const item = {
    hidden: { opacity: 0, y: 20 },
    show: { opacity: 1, y: 0, transition: { type: "spring", stiffness: 300, damping: 24 } }
  };

  if (selectedIncidentId) {
    return (
      <AnimatePresence>
        <motion.div initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }} className="space-y-6 pb-12">
          <button 
            onClick={() => setSelectedIncidentId(null)}
            className="flex items-center gap-2 text-slate-400 hover:text-white transition-colors text-sm font-bold bg-white/5 hover:bg-white/10 px-4 py-2 rounded-xl"
          >
            <ArrowLeft className="w-4 h-4" /> Back to Incidents
          </button>
          
          {detailLoading || !incidentDetail ? (
            <div className="text-slate-400 h-64 flex items-center justify-center font-medium animate-pulse">Loading Incident Details...</div>
          ) : (
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <div>
                  <h1 className="text-4xl font-black tracking-tight text-white flex items-center gap-3">
                    <ShieldAlert className="w-8 h-8 text-rose-400" />
                    Incident {incidentDetail.incident.id}
                  </h1>
                  <p className="text-slate-400 mt-2 text-sm font-medium">
                    Created at {new Date(incidentDetail.incident.created_at).toLocaleString()}
                  </p>
                </div>
                <div className={`px-4 py-2 rounded-xl text-xs font-black uppercase tracking-widest border ${getRootCauseBadge(incidentDetail.root_cause)} shadow-inner`}>
                  {incidentDetail.root_cause}
                </div>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2 space-y-6">
                  {/* Affected Query */}
                  <div className="glass-card-strong rounded-3xl p-8 border border-white/10">
                    <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest mb-3">Affected Query</p>
                    <p className="text-white font-bold text-2xl leading-snug">"{incidentDetail.incident.query}"</p>
                  </div>

                  {/* Drift Analysis */}
                  <div className="glass-card-strong rounded-3xl p-8 border border-white/10 space-y-6">
                    <div className="flex items-center justify-between border-b border-white/10 pb-4">
                      <p className="text-sm text-slate-300 font-black uppercase tracking-widest">Drift Analysis</p>
                      <div className="flex gap-6">
                        <div className="text-right">
                          <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest">Similarity</p>
                          <p className="text-xl font-black text-slate-200">{formatSimilarity(incidentDetail.drift_report.similarity)}</p>
                        </div>
                        <div className="text-right">
                          <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest">Drift Score</p>
                          <p className="text-xl font-black text-rose-400 drop-shadow-[0_0_8px_rgba(251,113,133,0.4)]">{formatScore(incidentDetail.incident.drift_score)}</p>
                        </div>
                      </div>
                    </div>
                    
                    <div className="grid grid-cols-2 gap-6">
                      <div className="glass-inner rounded-2xl p-5 border border-white/5">
                        <p className="text-[10px] text-slate-400 font-black uppercase tracking-widest mb-3">Baseline</p>
                        <div className="space-y-3">
                          <div>
                            <p className="text-[10px] text-slate-500 font-bold uppercase">Model</p>
                            <p className="font-black text-slate-200">{incidentDetail.drift_report.baseline_model}</p>
                          </div>
                          <div>
                            <p className="text-[10px] text-slate-500 font-bold uppercase">Prompt</p>
                            <p className="font-black text-slate-200">{incidentDetail.drift_report.baseline_prompt}</p>
                          </div>
                        </div>
                      </div>
                      <div className="glass-inner rounded-2xl p-5 border border-white/5">
                        <p className="text-[10px] text-slate-400 font-black uppercase tracking-widest mb-3">Candidate</p>
                        <div className="space-y-3">
                          <div>
                            <p className="text-[10px] text-slate-500 font-bold uppercase">Model</p>
                            <p className="font-black text-slate-200">{incidentDetail.drift_report.candidate_model}</p>
                          </div>
                          <div>
                            <p className="text-[10px] text-slate-500 font-bold uppercase">Prompt</p>
                            <p className="font-black text-slate-200">{incidentDetail.drift_report.candidate_prompt}</p>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Right Column: Engine Evidence & Fix */}
                <div className="space-y-6">
                  <div className="glass-card-strong rounded-3xl p-6 border border-white/10 relative overflow-hidden">
                    <div className="absolute inset-0 bg-gradient-to-br from-indigo-500/10 to-cyan-500/10"></div>
                    <div className="relative z-10 flex items-center gap-2 mb-4">
                      <Activity className="w-4 h-4 text-cyan-400" />
                      <p className="text-xs font-black text-slate-300 uppercase tracking-widest">Statistical Confidence</p>
                    </div>
                    <div className="relative z-10 grid grid-cols-3 gap-4">
                      <div className="bg-black/20 p-3 rounded-xl border border-white/5">
                        <p className="text-[10px] text-slate-500 font-bold uppercase mb-1">Mean Drift</p>
                        <p className="text-lg font-black text-slate-200">{formatScore(incidentDetail.incident.mean_drift)}</p>
                      </div>
                      <div className="bg-black/20 p-3 rounded-xl border border-white/5">
                        <p className="text-[10px] text-slate-500 font-bold uppercase mb-1">95% CI</p>
                        <p className="text-sm font-black text-slate-200 mt-1">
                          {formatCI(incidentDetail.incident.ci_lower, incidentDetail.incident.ci_upper)}
                        </p>
                      </div>
                      <div className="bg-black/20 p-3 rounded-xl border border-white/5">
                        <p className="text-[10px] text-slate-500 font-bold uppercase mb-1">Sample Count</p>
                        <p className="text-lg font-black text-slate-200">N={incidentDetail.incident.sample_count}</p>
                      </div>
                    </div>
                  </div>

                  <div className="bg-black/40 rounded-3xl p-6 border border-indigo-500/20 shadow-inner relative overflow-hidden">
                    <div className="absolute inset-0 bg-gradient-to-b from-indigo-500/10 to-transparent"></div>
                    <div className="relative z-10 flex items-center gap-2 mb-6 border-b border-white/10 pb-4">
                      <Terminal className="w-5 h-5 text-indigo-400" />
                      <p className="text-sm text-slate-300 font-black uppercase tracking-widest">Engine Evidence</p>
                    </div>
                    
                    <div className="relative z-10 space-y-4">
                      <div className="flex justify-between items-center bg-black/20 px-4 py-3 rounded-xl border border-white/5">
                        <span className="text-xs font-bold text-slate-400 uppercase">Confidence</span>
                        <span className="text-sm font-black text-emerald-400">{formatScore(incidentDetail.incident.confidence)}</span>
                      </div>
                      
                      <div className="space-y-3">
                        <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest">Top Contributing Factors</p>
                        <ul className="space-y-3">
                          {incidentDetail.evidence && incidentDetail.evidence.map((ev, i) => {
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
                  </div>

                  <div className="glass-card-strong rounded-3xl p-6 border border-emerald-500/20 relative overflow-hidden">
                    <div className="absolute inset-0 bg-gradient-to-b from-emerald-500/5 to-transparent"></div>
                    <div className="relative z-10">
                      <p className="text-[10px] text-emerald-500 font-black uppercase tracking-widest mb-3">Recommended Fix</p>
                      <p className="text-sm font-bold text-slate-200 leading-relaxed">
                        {incidentDetail.recommendation || "No specific recommendation generated."}
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}
        </motion.div>
      </AnimatePresence>
    );
  }

  return (
    <div className="space-y-8 pb-12">
      <div>
        <h1 className="text-4xl font-black tracking-tight text-white flex items-center gap-3">
          <AlertTriangle className="w-8 h-8 text-rose-400" />
          Incidents
        </h1>
        <p className="text-slate-400 mt-2 text-sm font-medium">
          Active investigations triggered by anomalous drift scores.
        </p>
      </div>

      {loading ? (
        <div className="text-slate-400 h-64 flex items-center justify-center font-medium animate-pulse">Fetching incidents...</div>
      ) : incidents.length === 0 ? (
        <motion.div initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} className="glass-card-strong rounded-3xl p-12 text-center flex flex-col items-center">
          <Activity className="w-16 h-16 text-emerald-400 mb-4 opacity-80" />
          <h2 className="text-xl font-black text-white mb-2">No Active Incidents</h2>
          <p className="text-slate-400 font-medium">System is operating within expected baseline drift tolerances.</p>
        </motion.div>
      ) : (
        <motion.div variants={container} initial="hidden" animate="show" className="space-y-4">
          {incidents.map((incident) => (
            <motion.div 
              variants={item} 
              key={incident.id} 
              onClick={() => setSelectedIncidentId(incident.id)}
              className="glass-card-strong rounded-2xl p-5 hover:bg-white/[0.08] transition-colors border border-white/10 cursor-pointer group flex items-center justify-between"
            >
              <div className="flex items-center gap-6">
                <div className="flex flex-col gap-2">
                  <span className="text-sm font-black text-slate-300 tracking-wide">{incident.id}</span>
                  <span className="text-[10px] font-black text-slate-500 uppercase tracking-widest">{incident.status}</span>
                </div>
                
                <div className="h-10 w-px bg-white/10 hidden md:block"></div>
                
                <div className="max-w-md truncate">
                  <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest mb-1">Query</p>
                  <p className="text-white font-bold text-sm truncate">"{incident.query}"</p>
                </div>
              </div>

              <div className="flex items-center gap-8">
                <div className="hidden lg:block text-right">
                  <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest mb-1">Root Cause</p>
                  <span className={`px-2 py-1 rounded-lg text-[10px] font-black uppercase tracking-widest border ${getRootCauseBadge(incident.root_cause)}`}>
                    {incident.root_cause}
                  </span>
                </div>
                <div className="text-right">
                  <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest mb-1">Drift Score</p>
                  <p className="text-lg font-black text-rose-400">{formatScore(incident.drift_score)}</p>
                </div>
              </div>
            </motion.div>
          ))}
        </motion.div>
      )}
    </div>
  );
}
