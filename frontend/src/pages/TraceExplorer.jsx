import React, { useState } from 'react';
import { Search, Activity } from 'lucide-react';
import API from '../utils/api';

export default function TraceExplorer() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;

    setLoading(true);
    try {
      const response = await API.get('/similar-traces', { params: { query } });
      setResults(response.data.results);
    } catch (error) {
      console.error("Search failed:", error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div>
        <h1 className="text-4xl font-black tracking-tight text-white flex items-center gap-3">
          <Activity className="w-8 h-8 text-cyan-400" />
          Trace Explorer
        </h1>
        <p className="text-slate-400 mt-2 text-sm font-medium">
          Semantic Search for conversational traces using vector embeddings.
        </p>
      </div>

      {/* Search Form */}
      <form onSubmit={handleSearch} className="relative max-w-2xl">
        <div className="relative">
          <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
            <Search className="h-5 w-5 text-slate-400" />
          </div>
          <input
            type="text"
            className="block w-full pl-11 pr-3 py-4 rounded-2xl leading-5 bg-black/20 border border-white/10 text-white placeholder-slate-400 focus:outline-none focus:border-cyan-500/50 text-sm transition-all"
            placeholder="Search traces semantically (e.g., 'What is hostel fee?')"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <div className="absolute inset-y-0 right-0 pr-2 flex items-center">
            <button
              type="submit"
              disabled={loading}
              className="bg-gradient-to-r from-cyan-500 to-indigo-500 hover:from-cyan-400 hover:to-indigo-400 text-white px-6 py-2.5 rounded-xl text-sm font-black uppercase tracking-widest focus:outline-none disabled:opacity-50 transition-all shadow-lg shadow-cyan-500/20"
            >
              {loading ? 'Searching...' : 'Search'}
            </button>
          </div>
        </div>
      </form>

      {/* Results List */}
      <div className="space-y-6 mt-8">
        <h2 className="text-xs font-black text-slate-400 uppercase tracking-widest">
          {results.length > 0 ? `Found ${results.length} similar traces` : 'No results to display'}
        </h2>

        {results.map((result, idx) => (
          <div key={idx} className="glass-card-strong rounded-3xl p-6 border border-white/10 hover:border-cyan-500/30 transition-all">
            <div className="flex justify-between items-start mb-4">
              <div className="flex items-center gap-3 flex-wrap">
                <Activity className="h-5 w-5 text-cyan-400" />
                <span className="text-[10px] font-black uppercase tracking-widest text-slate-200 bg-white/10 px-3 py-1.5 rounded-xl border border-white/5">
                  {result.metadata.model_name || 'unknown-model'}
                </span>
                <span className="text-[10px] font-black uppercase tracking-widest text-indigo-300 bg-indigo-500/20 px-3 py-1.5 rounded-xl border border-indigo-500/20">
                  {result.metadata.prompt_version || 'v1'}
                </span>
                <span className="text-[10px] font-bold text-slate-500 ml-1">
                  {result.metadata.timestamp ? new Date(result.metadata.timestamp).toLocaleString() : 'Just now'}
                </span>
              </div>
              <div className="text-[10px] font-black uppercase tracking-widest px-3 py-1.5 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                Score: {result.score.toFixed(4)}
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
              <div className="glass-inner rounded-2xl p-5 border border-white/5 space-y-3">
                <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest border-b border-white/10 pb-2">Query</p>
                <div className="text-sm text-slate-300 font-medium bg-black/20 p-4 rounded-xl border border-white/5">
                  {result.metadata.query}
                </div>
              </div>
              <div className="glass-inner rounded-2xl p-5 border border-white/5 space-y-3">
                <p className="text-[10px] text-slate-500 font-black uppercase tracking-widest border-b border-white/10 pb-2">Response</p>
                <div className="text-sm text-slate-300 font-medium bg-black/20 p-4 rounded-xl border border-white/5">
                  {result.metadata.response}
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
