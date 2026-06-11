import React from 'react';
import { Network, Database, BrainCircuit, Activity, Cpu, Code2, LineChart, Target, Lightbulb, Server } from 'lucide-react';

export default function Architecture() {
  return (
    <div className="space-y-8 animate-fade-in pb-12">
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight text-slate-800 flex items-center gap-3">
          <Network className="w-8 h-8 text-fuchsia-500" />
          System Architecture
        </h1>
        <p className="text-slate-500 mt-1.5 text-sm">
          Understanding the data flow and machine learning pipeline of DriftGuard.
        </p>
      </div>

      <div className="glass-card rounded-2xl p-8">
        <h2 className="text-xl font-bold text-slate-800 mb-8">Data Ingestion & Machine Learning Pipeline</h2>
        
        {/* Pipeline Diagram */}
        <div className="flex flex-col md:flex-row items-center justify-between gap-4 md:gap-2 max-w-5xl mx-auto">
          
          {/* Step 1: Trace Ingestion */}
          <div className="flex flex-col items-center group">
            <div className="w-20 h-20 rounded-2xl bg-indigo-50 border border-indigo-200 flex items-center justify-center group-hover:scale-110 group-hover:bg-indigo-100 transition-all shadow-sm">
              <Code2 className="w-10 h-10 text-indigo-500" />
            </div>
            <p className="text-slate-800 font-bold mt-4 text-center text-sm">1. Trace Ingestion</p>
            <p className="text-xs text-slate-400 text-center w-32 mt-1">Capture raw User Query & AI Response</p>
          </div>

          <div className="h-8 w-px md:w-16 md:h-px bg-slate-200"></div>

          {/* Step 2: Embeddings */}
          <div className="flex flex-col items-center group">
            <div className="w-20 h-20 rounded-2xl bg-emerald-50 border border-emerald-200 flex items-center justify-center group-hover:scale-110 group-hover:bg-emerald-100 transition-all shadow-sm">
              <Database className="w-10 h-10 text-emerald-500" />
            </div>
            <p className="text-slate-800 font-bold mt-4 text-center text-sm">2. Vector Search</p>
            <p className="text-xs text-slate-400 text-center w-32 mt-1">all-MiniLM-L6-v2 + Qdrant DB</p>
          </div>

          <div className="h-8 w-px md:w-16 md:h-px bg-slate-200"></div>

          {/* Step 3: Clustering */}
          <div className="flex flex-col items-center group">
            <div className="w-20 h-20 rounded-2xl bg-fuchsia-50 border border-fuchsia-200 flex items-center justify-center group-hover:scale-110 group-hover:bg-fuchsia-100 transition-all shadow-sm">
              <BrainCircuit className="w-10 h-10 text-fuchsia-500" />
            </div>
            <p className="text-slate-800 font-bold mt-4 text-center text-sm">3. Unsupervised ML</p>
            <p className="text-xs text-slate-400 text-center w-32 mt-1">UMAP + HDBSCAN Topic Extraction</p>
          </div>

          <div className="h-8 w-px md:w-16 md:h-px bg-slate-200"></div>

          {/* Step 4: RAGAS Eval */}
          <div className="flex flex-col items-center group">
            <div className="w-20 h-20 rounded-2xl bg-amber-50 border border-amber-200 flex items-center justify-center group-hover:scale-110 group-hover:bg-amber-100 transition-all shadow-sm">
              <Cpu className="w-10 h-10 text-amber-500" />
            </div>
            <p className="text-slate-800 font-bold mt-4 text-center text-sm">4. LLM-as-a-Judge</p>
            <p className="text-xs text-slate-400 text-center w-32 mt-1">RAGAS Framework (Faithfulness/Relevance)</p>
          </div>
        </div>
      </div>

      <div className="glass-card rounded-2xl p-8">
        <h2 className="text-xl font-bold text-slate-800 mb-8">Observability & Auto-Remediation Loop</h2>
        
        {/* Observability Loop */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-5">
          
          <div className="glass-inner p-6 rounded-2xl flex flex-col gap-3 hover:bg-white/60 transition-colors">
            <LineChart className="w-8 h-8 text-indigo-500" />
            <h3 className="text-base font-bold text-slate-800">5. Behavioral DNA</h3>
            <p className="text-sm text-slate-500">Aggregates precision, recall, and hallucination metrics into a 5-dimensional signature.</p>
          </div>

          <div className="glass-inner p-6 rounded-2xl flex flex-col gap-3 hover:bg-white/60 transition-colors">
            <Activity className="w-8 h-8 text-rose-500" />
            <h3 className="text-base font-bold text-slate-800">6. Drift Detection</h3>
            <p className="text-sm text-slate-500">Calculates rolling averages and Z-Scores to automatically flag anomalous metric degradations.</p>
          </div>

          <div className="glass-inner p-6 rounded-2xl flex flex-col gap-3 hover:bg-white/60 transition-colors">
            <Target className="w-8 h-8 text-fuchsia-500" />
            <h3 className="text-base font-bold text-slate-800">7. Root Cause</h3>
            <p className="text-sm text-slate-500">Mathematically links metrics drops (e.g. Groundedness) to specific components (e.g. Retriever).</p>
          </div>

          <div className="glass-inner p-6 rounded-2xl flex flex-col gap-3 hover:bg-white/60 transition-colors">
            <Lightbulb className="w-8 h-8 text-amber-500" />
            <h3 className="text-base font-bold text-slate-800">8. Remediation</h3>
            <p className="text-sm text-slate-500">Generates prescriptive engineering actions (e.g. "Increase top-K") to fix the identified root cause.</p>
          </div>

        </div>
      </div>
    </div>
  );
}
