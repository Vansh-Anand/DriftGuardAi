import React, { useState, useEffect } from 'react';
import { Database } from 'lucide-react';
import {
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ZAxis
} from 'recharts';
import API from '../utils/api';

const COLORS = ['#6366F1', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6', '#EC4899', '#14B8A6'];

export default function Clusters() {
  const [clusters, setClusters] = useState([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  useEffect(() => {
    fetchClusters();
  }, []);

  const fetchClusters = async () => {
    setLoading(true);
    try {
      const response = await API.get('/clusters');
      setClusters(response.data.clusters);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateBenchmark = async () => {
    setGenerating(true);
    try {
      const response = await API.post('/generate-benchmark');
      alert(`Benchmark generation complete: ${response.data.benchmarks_created} traces selected.`);
    } catch (err) {
      console.error(err);
      alert('Failed to generate benchmark');
    } finally {
      setGenerating(false);
    }
  };

  const handleRunClustering = async () => {
    setGenerating(true);
    try {
      const response = await API.post('/clusters/generate');
      setClusters(response.data.clusters);
    } catch (err) {
      console.error(err);
      alert('Failed to run clustering');
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-4xl font-black tracking-tight text-white flex items-center gap-3">
            <Database className="w-8 h-8 text-cyan-400" />
            Semantic Clusters
          </h1>
          <p className="text-slate-400 mt-2 text-sm font-medium">HDBSCAN-clustered user queries and automatic topic discovery.</p>
        </div>
        <div className="flex gap-4">
          <button
            onClick={handleRunClustering}
            disabled={generating}
            className="flex items-center gap-2 bg-gradient-to-r from-purple-500 to-pink-500 hover:from-purple-400 hover:to-pink-400 text-white px-6 py-2.5 rounded-xl text-sm font-black uppercase tracking-widest focus:outline-none disabled:opacity-50 transition-all shadow-lg shadow-purple-500/20"
          >
            <Database className="w-4 h-4" />
            {generating ? 'Running...' : 'Run Clustering (HDBSCAN)'}
          </button>
          <button
            onClick={handleGenerateBenchmark}
            disabled={generating || clusters.length === 0}
            className="flex items-center gap-2 bg-gradient-to-r from-cyan-500 to-indigo-500 hover:from-cyan-400 hover:to-indigo-400 text-white px-6 py-2.5 rounded-xl text-sm font-black uppercase tracking-widest focus:outline-none disabled:opacity-50 transition-all shadow-lg shadow-cyan-500/20"
          >
            <Database className="w-4 h-4" />
            {generating ? 'Generating...' : 'Build Benchmarks'}
          </button>
        </div>
      </div>

      {loading ? (
        <div className="flex justify-center items-center h-64 text-slate-400 font-medium">
          Loading clusters...
        </div>
      ) : clusters.length === 0 ? (
        <div className="text-center p-12 glass-card-strong rounded-3xl border border-white/10 text-slate-400">
          No clusters found. Ensure you have traces in Qdrant before clustering.
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">

          {/* Scatter Plot */}
          <div className="col-span-2 glass-card-strong rounded-3xl border border-white/10 p-6">
            <h2 className="text-lg font-bold text-white mb-4">UMAP Projection</h2>
            <div className="h-[400px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis type="number" dataKey="x" name="UMAP 1" stroke="#94A3B8" tick={false} />
                  <YAxis type="number" dataKey="y" name="UMAP 2" stroke="#94A3B8" tick={false} />
                  <ZAxis type="number" range={[60, 60]} />
                  <Tooltip
                    cursor={{ strokeDasharray: '3 3' }}
                    contentStyle={{ background: 'rgba(255,255,255,0.85)', backdropFilter: 'blur(12px)', border: '1px solid rgba(255,255,255,0.5)', borderRadius: '12px', boxShadow: '0 4px 20px rgba(0,0,0,0.08)', color: '#1E293B' }}
                  />
                  {clusters.map((cluster, index) => (
                    <Scatter
                      key={cluster.id}
                      name={cluster.name}
                      data={cluster.points}
                      fill={cluster.is_outlier ? '#94A3B8' : COLORS[index % COLORS.length]}
                    />
                  ))}
                </ScatterChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Cluster List */}
          <div className="glass-card-strong rounded-3xl border border-white/10 p-6 overflow-y-auto max-h-[480px]">
            <h2 className="text-lg font-bold text-white mb-4">Identified Topics</h2>
            <div className="space-y-4">
              {clusters.map((cluster, idx) => (
                <div key={cluster.id} className="p-4 rounded-2xl glass-inner bg-black/20 border border-white/5 hover:border-cyan-500/30 transition-all">
                  <div className="flex justify-between items-start mb-2">
                    <h3 className="font-bold text-slate-200 flex items-center gap-2 text-sm">
                      <div className="w-3 h-3 rounded-full" style={{ backgroundColor: cluster.is_outlier ? '#94A3B8' : COLORS[idx % COLORS.length] }} />
                      {cluster.name}
                    </h3>
                  </div>
                  <div className="grid grid-cols-2 gap-2 my-3">
                    <div className="bg-white/5 px-3 py-2 rounded-lg border border-white/5 text-center">
                      <span className="block text-[10px] text-slate-400 uppercase tracking-widest font-bold">Size</span>
                      <span className="block text-slate-200 font-black text-sm">{cluster.size}</span>
                    </div>
                    <div className="bg-white/5 px-3 py-2 rounded-lg border border-white/5 text-center">
                      <span className="block text-[10px] text-slate-400 uppercase tracking-widest font-bold">Avg Drift</span>
                      <span className="block text-slate-200 font-black text-sm">{cluster.avg_drift ? (cluster.avg_drift * 100).toFixed(0) + '%' : '0%'}</span>
                    </div>
                    <div className="bg-white/5 px-3 py-2 rounded-lg border border-white/5 text-center">
                      <span className="block text-[10px] text-slate-400 uppercase tracking-widest font-bold">Threshold</span>
                      <span className="block text-slate-200 font-black text-sm">20%</span>
                    </div>
                    <div className="bg-white/5 px-3 py-2 rounded-lg border border-white/5 text-center">
                      <span className="block text-[10px] text-slate-400 uppercase tracking-widest font-bold">Status</span>
                      <span className={`block font-black text-sm ${cluster.status === 'High Drift' ? 'text-rose-400' : 'text-emerald-400'}`}>
                        {cluster.status}
                      </span>
                    </div>
                  </div>
                  <div className="text-sm text-slate-300 mt-3">
                    <span className="font-black text-slate-500 text-[10px] uppercase tracking-widest block mb-1">Representative Query</span>
                    <div className="bg-white/5 p-3 rounded-xl border border-white/5 italic line-clamp-2">
                      "{cluster.representative_query}"
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

        </div>
      )}
    </div>
  );
}
