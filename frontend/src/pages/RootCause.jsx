import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Target, ArrowRight, Activity, GitCommit, Search } from 'lucide-react';
import API from '../utils/api';

export default function RootCause() {
  const [causes, setCauses] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchCauses();
  }, []);

  const fetchCauses = async () => {
    setLoading(true);
    try {
      const response = await API.get('/root-causes');
      setCauses(response.data.reports.filter(r => r.drift_score >= 20));
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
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
      transition: { staggerChildren: 0.15 }
    }
  };

  const item = {
    hidden: { opacity: 0, x: -20 },
    show: { opacity: 1, x: 0, transition: { type: "spring", stiffness: 250, damping: 25 } }
  };

  return (
    <div className="space-y-8 pb-12">
      <div>
        <h1 className="text-4xl font-black tracking-tight text-white flex items-center gap-3">
          <Target className="w-8 h-8 text-indigo-400" />
          Root Cause Engine
        </h1>
        <p className="text-slate-400 mt-2 text-sm font-medium">
          SHAP/XGBoost causal logic isolating drift regressions.
        </p>

        {!loading && causes.length > 0 && (
          <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="mt-6 flex flex-wrap gap-4">
            <div className="glass-inner rounded-xl px-4 py-2 border border-white/5 flex items-center gap-3">
              <span className="text-[10px] font-black text-slate-500 uppercase tracking-widest">Training Mode</span>
              <span className={`text-xs font-black px-2 py-1 rounded-md border ${
                causes[0].training_mode === 'SYNTHETIC_BOOTSTRAP' ? 'bg-amber-500/10 text-amber-400 border-amber-500/30' :
                causes[0].training_mode === 'HYBRID' ? 'bg-indigo-500/10 text-indigo-400 border-indigo-500/30' :
                'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
              }`}>
                {(causes[0].training_mode || 'SYNTHETIC_BOOTSTRAP').replace('_', ' ')}
              </span>
            </div>
            <div className="glass-inner rounded-xl px-4 py-2 border border-white/5 flex items-center gap-3">
              <span className="text-[10px] font-black text-slate-500 uppercase tracking-widest">Real Samples</span>
              <span className="text-sm font-black text-white">{causes[0].real_sample_count || 0}</span>
            </div>
            <div className="glass-inner rounded-xl px-4 py-2 border border-white/5 flex items-center gap-3">
              <span className="text-[10px] font-black text-slate-500 uppercase tracking-widest">Version</span>
              <span className="text-sm font-black text-indigo-400">{causes[0].model_version || 'RCA-v1.0'}</span>
            </div>
            <div className="glass-inner rounded-xl px-4 py-2 border border-fuchsia-500/20 bg-fuchsia-500/5 flex items-center gap-3">
              <span className="text-[10px] font-black text-fuchsia-400 uppercase tracking-widest">Long Response Analysis Enabled</span>
              <span className="text-sm font-black text-fuchsia-300">✓</span>
            </div>
          </motion.div>
        )}
      </div>

      {loading ? (
        <div className="text-slate-400 h-64 flex items-center justify-center font-medium animate-pulse">Analyzing drift factors...</div>
      ) : causes.length === 0 ? (
        <motion.div initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} className="glass-card-strong rounded-3xl p-12 text-center flex flex-col items-center">
          <Activity className="w-16 h-16 text-emerald-400 mb-4 opacity-80" />
          <h2 className="text-xl font-black text-white mb-2">No Significant Drift</h2>
          <p className="text-slate-400 font-medium">Your system configuration is currently stable.</p>
        </motion.div>
      ) : (
        <div className="relative pl-6 md:pl-8">
          {/* Timeline continuous line */}
          <div className="absolute left-[39px] md:left-[47px] top-6 bottom-6 w-0.5 bg-gradient-to-b from-indigo-500/50 via-cyan-500/30 to-transparent shadow-[0_0_8px_rgba(99,102,241,0.5)]"></div>

          <motion.div variants={container} initial="hidden" animate="show" className="space-y-8">
            {causes.map((cause, index) => (
              <motion.div variants={item} key={cause.id} className="relative flex items-start gap-6 group">
                
                {/* Timeline node */}
                <div className="relative z-10 flex flex-col items-center mt-4">
                  <div className="w-8 h-8 rounded-full bg-[#0B0F19] border-2 border-indigo-500 flex items-center justify-center shadow-[0_0_15px_rgba(99,102,241,0.4)] group-hover:scale-125 transition-transform">
                    <Search className="w-3.5 h-3.5 text-indigo-400" />
                  </div>
                </div>

                <div className="flex-1 glass-card-strong rounded-3xl p-6 lg:p-8 hover:bg-white/[0.08] transition-all border border-white/10 group-hover:border-indigo-500/30">
                  
                  <div className="flex flex-col md:flex-row justify-between items-start md:items-center pb-4 border-b border-white/10 gap-4 md:gap-0">
                    <span className="text-sm font-black text-slate-300">Query: "{cause.query}"</span>
                    <span className={`px-3 py-1.5 rounded-xl text-[10px] font-black uppercase tracking-widest border ${getRootCauseBadge(cause.root_cause)} shadow-inner`}>
                      {cause.root_cause}
                    </span>
                  </div>

                  <div className="flex flex-col lg:flex-row items-stretch gap-6 mt-5">
                    
                    {/* Logic Engine display */}
                    <div className="flex-1 space-y-4">
                      <div className="glass-inner rounded-2xl p-4 flex items-center justify-between border border-white/5 relative overflow-hidden group/item">
                        <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/5 to-transparent -translate-x-full group-hover/item:animate-[shimmer_1.5s_infinite]"></div>
                        <span className="text-[10px] font-black text-slate-500 w-16 uppercase tracking-widest">Model</span>
                        <span className="text-sm font-bold text-slate-200">{cause.baseline_model}</span>
                        <ArrowRight className="w-4 h-4 text-slate-500" />
                        <span className="text-sm font-bold text-slate-200">{cause.candidate_model}</span>
                        {cause.baseline_model !== cause.candidate_model ? (
                          <span className="text-[10px] font-black text-rose-400 ml-2 border border-rose-500/30 bg-rose-500/10 px-2 py-1 rounded-md">CHANGED</span>
                        ) : (
                          <span className="text-[10px] font-black text-emerald-400 ml-2 border border-emerald-500/30 bg-emerald-500/10 px-2 py-1 rounded-md">STATIC</span>
                        )}
                      </div>
                      
                      <div className="glass-inner rounded-2xl p-4 flex items-center justify-between border border-white/5 relative overflow-hidden group/item">
                        <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/5 to-transparent -translate-x-full group-hover/item:animate-[shimmer_1.5s_infinite]"></div>
                        <span className="text-[10px] font-black text-slate-500 w-16 uppercase tracking-widest">Prompt</span>
                        <span className="text-sm font-bold text-slate-200">{cause.baseline_prompt}</span>
                        <ArrowRight className="w-4 h-4 text-slate-500" />
                        <span className="text-sm font-bold text-slate-200">{cause.candidate_prompt}</span>
                        {cause.baseline_prompt !== cause.candidate_prompt ? (
                          <span className="text-[10px] font-black text-amber-400 ml-2 border border-amber-500/30 bg-amber-500/10 px-2 py-1 rounded-md">CHANGED</span>
                        ) : (
                          <span className="text-[10px] font-black text-emerald-400 ml-2 border border-emerald-500/30 bg-emerald-500/10 px-2 py-1 rounded-md">STATIC</span>
                        )}
                      </div>
                    </div>

                    {/* Deterministic Conclusion */}
                    <div className="w-full lg:w-64 bg-black/40 rounded-2xl p-5 border border-white/10 flex flex-col justify-center shadow-inner relative overflow-hidden">
                      <div className="absolute inset-0 bg-gradient-to-b from-indigo-500/10 to-transparent"></div>
                      <div className="relative z-10 flex items-center justify-between mb-3">
                        <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest">Confidence</p>
                        <span className="text-sm font-black text-emerald-400">{cause.confidence ? `${cause.confidence}%` : 'N/A'}</span>
                      </div>
                      <div className="relative z-10">
                        <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest mb-2">Evidence</p>
                        <ul className="space-y-1.5">
                          {cause.evidence ? (
                            (() => {
                              try {
                                const parsed = JSON.parse(cause.evidence);
                                return parsed.map((ev, i) => (
                                  <li key={i} className="text-xs font-medium text-slate-300 flex items-start gap-2">
                                    <div className="w-1 h-1 rounded-full bg-indigo-500 mt-1.5 shrink-0" />
                                    {ev}
                                  </li>
                                ));
                              } catch (e) {
                                return <li className="text-xs text-slate-400">{cause.evidence}</li>;
                              }
                            })()
                          ) : (
                            <li className="text-xs text-slate-400 font-medium">Legacy trace (no evidence recorded)</li>
                          )}
                        </ul>
                      </div>
                    </div>

                  </div>
                  
                </div>
              </motion.div>
            ))}
          </motion.div>
        </div>
      )}
    </div>
  );
}
