import React, { useState, useEffect } from 'react';
import { Fingerprint } from 'lucide-react';
import { Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer, Legend, Tooltip } from 'recharts';
import API from '../utils/api';

export default function BehavioralDNA() {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDNA();
  }, []);

  const fetchDNA = async () => {
    setLoading(true);
    try {
      const response = await API.get('/behavioral-dna');
      setData(response.data.dna);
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
          <Fingerprint className="w-8 h-8 text-indigo-500" />
          Behavioral DNA
        </h1>
        <p className="text-slate-500 mt-1.5 text-sm">
          Measurable fingerprints of your AI system's behavior across quality dimensions.
        </p>
      </div>

      {loading ? (
        <div className="text-slate-400 h-64 flex items-center justify-center font-medium">Loading Behavioral DNA Profile...</div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">

          {/* Radar Chart */}
          <div className="col-span-2 glass-card rounded-2xl p-6 flex flex-col items-center">
            <h2 className="text-lg font-bold text-slate-800 mb-1 self-start">DNA Profile Comparison</h2>
            <p className="text-sm text-slate-500 mb-5 self-start">Visualizing shifts in AI behavior between the current version and the previous baseline.</p>

            <div className="h-[500px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart cx="50%" cy="50%" outerRadius="75%" data={data}>
                  <PolarGrid stroke="#CBD5E1" />
                  <PolarAngleAxis dataKey="subject" tick={{ fill: '#475569', fontSize: 13, fontWeight: 500 }} />
                  <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fill: '#94A3B8' }} />
                  <Radar name="Current DNA" dataKey="current" stroke="#4F46E5" fill="#4F46E5" fillOpacity={0.3} />
                  <Radar name="Previous DNA" dataKey="previous" stroke="#94A3B8" fill="#94A3B8" fillOpacity={0.15} />
                  <Tooltip contentStyle={{ background: 'rgba(255,255,255,0.85)', backdropFilter: 'blur(12px)', border: '1px solid rgba(255,255,255,0.5)', borderRadius: '12px', boxShadow: '0 4px 20px rgba(0,0,0,0.08)', color: '#1E293B' }} />
                  <Legend wrapperStyle={{ paddingTop: '20px' }} />
                </RadarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Delta Panel */}
          <div className="glass-card rounded-2xl p-6 overflow-y-auto max-h-[600px]">
            <h2 className="text-lg font-bold text-slate-800 mb-5">Trait Analysis</h2>
            <div className="space-y-4">
              {data.map((trait, idx) => {
                const diff = trait.current - trait.previous;
                const isPositive = diff > 0;
                const isNegative = diff < 0;
                const isGood = trait.subject === "Hallucination Risk" ? isNegative : isPositive;
                const isBad = trait.subject === "Hallucination Risk" ? isPositive : isNegative;

                return (
                  <div key={idx} className="p-4 rounded-xl glass-inner">
                    <h3 className="font-semibold text-slate-700 mb-1">{trait.subject}</h3>
                    <div className="flex justify-between items-end">
                      <div className="text-2xl font-extrabold text-slate-800">{trait.current}</div>

                      {diff === 0 ? (
                        <span className="text-sm text-slate-400 font-medium">No Change</span>
                      ) : (
                        <span className={`text-sm font-semibold ${isGood ? 'text-emerald-500' : isBad ? 'text-rose-500' : 'text-slate-400'}`}>
                          {diff > 0 ? '+' : ''}{diff} pts
                        </span>
                      )}
                    </div>
                    <div className="w-full bg-slate-200 rounded-full h-1.5 mt-3 overflow-hidden">
                      <div
                        className={`h-1.5 rounded-full ${trait.subject === "Hallucination Risk" ? 'bg-amber-400' : 'bg-indigo-500'}`}
                        style={{ width: `${trait.current}%` }}
                      ></div>
                    </div>
                  </div>
                )
              })}
            </div>
          </div>

        </div>
      )}
    </div>
  );
}
