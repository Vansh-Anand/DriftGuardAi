import React, { useState, useEffect } from 'react';
import { Layers, CheckCircle } from 'lucide-react';
import API from '../utils/api';

export default function Benchmarks() {
  const [benchmarks, setBenchmarks] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchBenchmarks();
  }, []);

  const fetchBenchmarks = async () => {
    setLoading(true);
    try {
      const response = await API.get('/benchmarks');
      setBenchmarks(response.data.benchmarks || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight text-slate-800 flex items-center gap-3">
          <Layers className="w-8 h-8 text-indigo-500" />
          Automated Benchmarks
        </h1>
        <p className="text-slate-500 mt-1.5 text-sm">
          Baseline evaluation datasets generated automatically from cluster centers.
        </p>
      </div>

      {loading ? (
        <div className="h-64 flex items-center justify-center text-slate-400 font-medium">Loading Benchmarks...</div>
      ) : benchmarks.length === 0 ? (
        <div className="glass-card rounded-2xl p-12 text-center text-slate-400">
          No benchmarks generated yet. Run the pipeline to build representative traces.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4">
          {benchmarks.map((b) => (
            <div key={b.id} className="glass-card rounded-2xl p-5">
              <div className="flex items-center gap-3 mb-4 flex-wrap">
                <span className="bg-indigo-50 text-indigo-600 border border-indigo-200 px-2.5 py-1 rounded-lg text-xs font-bold uppercase tracking-wider">
                  Cluster: {b.cluster_name}
                </span>
                <span className="text-xs text-slate-400 font-medium">Model: {b.model_name}</span>
              </div>
              <div className="space-y-3">
                <div className="glass-inner p-4 rounded-xl">
                  <p className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Query</p>
                  <p className="text-slate-700 text-sm">{b.query}</p>
                </div>
                <div className="glass-inner p-4 rounded-xl">
                  <p className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">Response</p>
                  <p className="text-slate-600 text-sm">{b.response}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
