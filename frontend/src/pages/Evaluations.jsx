import React, { useState, useEffect } from 'react';
import { Activity, ShieldCheck, Target, Crosshair, RefreshCw } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import API from '../utils/api';

export default function Evaluations() {
  const [data, setData] = useState({ health_score: 0, averages: {}, trends: [] });
  const [loading, setLoading] = useState(true);
  const [evaluating, setEvaluating] = useState(false);

  useEffect(() => {
    fetchResults();
  }, []);

  const fetchResults = async () => {
    setLoading(true);
    try {
      const response = await API.get('/evaluation-results');
      setData(response.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleRunEvaluation = async () => {
    setEvaluating(true);
    try {
      const response = await API.post('/run-evaluation');
      alert(`Evaluation complete! Benchmarks evaluated: ${response.data.evaluations_run}. ${response.data.is_mock ? '(Mock Mode)' : '(Gemini Mode)'}`);
      fetchResults();
    } catch (err) {
      console.error(err);
      alert('Failed to run evaluation. Do you have benchmark sets created?');
    } finally {
      setEvaluating(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-slate-800">LLM Evaluation</h1>
          <p className="text-slate-500 mt-1.5 text-sm">Continuously measure answer quality using RAGAS.</p>
        </div>
        <button
          onClick={handleRunEvaluation}
          disabled={evaluating}
          className="flex items-center gap-2 bg-emerald-600 text-white px-5 py-2.5 rounded-full text-sm font-semibold hover:bg-emerald-500 disabled:opacity-50 transition-all shadow-lg shadow-emerald-500/20"
        >
          <RefreshCw className={`w-4 h-4 ${evaluating ? 'animate-spin' : ''}`} />
          {evaluating ? 'Evaluating...' : 'Run Evaluation'}
        </button>
      </div>

      {loading ? (
        <div className="text-slate-400 h-64 flex items-center justify-center font-medium">Loading evaluation metrics...</div>
      ) : (
        <>
          {/* Top Score Cards */}
          <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
            <div className="col-span-1 md:col-span-1 glass-card-strong rounded-2xl p-6 flex flex-col justify-center items-center text-center relative overflow-hidden">
              <div className="absolute top-0 right-0 p-3 opacity-5">
                <ShieldCheck className="w-24 h-24 text-emerald-500" />
              </div>
              <p className="text-sm font-semibold text-slate-400 mb-2 z-10">Overall Health</p>
              <h2 className={`text-4xl font-extrabold z-10 ${data.health_score > 80 ? 'text-emerald-500' : 'text-amber-500'}`}>
                {data.health_score}
              </h2>
            </div>

            <div className="col-span-1 md:col-span-4 grid grid-cols-2 md:grid-cols-4 gap-4">
              <ScoreCard title="Faithfulness" value={data.averages.faithfulness} icon={ShieldCheck} color="text-indigo-500" />
              <ScoreCard title="Relevance" value={data.averages.relevance} icon={Target} color="text-emerald-500" />
              <ScoreCard title="Precision" value={data.averages.precision} icon={Crosshair} color="text-amber-500" />
              <ScoreCard title="Recall" value={data.averages.recall} icon={Activity} color="text-pink-500" />
            </div>
          </div>

          {/* Trend Chart */}
          <div className="glass-card rounded-2xl p-6">
            <h2 className="text-lg font-bold text-slate-800 mb-5">Quality Metrics Over Time</h2>
            {data.trends.length === 0 ? (
              <div className="text-slate-400 text-center h-64 flex items-center justify-center font-medium">
                No evaluation data available. Run an evaluation to see trends.
              </div>
            ) : (
              <div className="h-[400px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.trends} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="timestamp" stroke="#94A3B8" fontSize={12} tickFormatter={(t) => t.split(' ')[0]} />
                    <YAxis stroke="#94A3B8" domain={[0, 1]} />
                    <Tooltip
                      contentStyle={{ background: 'rgba(255,255,255,0.85)', backdropFilter: 'blur(12px)', border: '1px solid rgba(255,255,255,0.5)', borderRadius: '12px', boxShadow: '0 4px 20px rgba(0,0,0,0.08)', color: '#1E293B' }}
                    />
                    <Legend />
                    <Line type="monotone" dataKey="faithfulness" stroke="#818CF8" strokeWidth={2} dot={{ r: 4 }} activeDot={{ r: 6 }} />
                    <Line type="monotone" dataKey="relevance" stroke="#34D399" strokeWidth={2} dot={{ r: 4 }} activeDot={{ r: 6 }} />
                    <Line type="monotone" dataKey="precision" stroke="#FBBF24" strokeWidth={2} dot={{ r: 4 }} activeDot={{ r: 6 }} />
                    <Line type="monotone" dataKey="recall" stroke="#F472B6" strokeWidth={2} dot={{ r: 4 }} activeDot={{ r: 6 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}

function ScoreCard({ title, value, icon: Icon, color }) {
  return (
    <div className="glass-card rounded-2xl p-5 flex flex-col justify-center">
      <div className="flex items-center justify-between mb-3">
        <p className="text-sm font-semibold text-slate-400">{title}</p>
        <Icon className={`w-5 h-5 ${color}`} />
      </div>
      <h3 className="text-2xl font-extrabold text-slate-800">{value !== undefined ? value : '—'}</h3>
    </div>
  );
}
