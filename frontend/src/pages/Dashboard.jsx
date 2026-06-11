import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { 
  Activity, 
  Network, 
  ShieldAlert, 
  TrendingUp,
  TrendingDown
} from 'lucide-react';
import { 
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar
} from 'recharts';
import API from '../utils/api';

export default function Dashboard() {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [data, setData] = useState({
    health: { health_score: 0, total_traces: 0, clusters_found: 0, drift_alerts: 0 },
    clusters: [],
    dna: [],
    alerts: [],
    clusterDrifts: [],
    driftTrends: [],
    dbHealth: { engine: "Unknown", database_name: "Unknown", database_size_mb: 0.0, index_health: "Unknown", status: "Unknown" }
  });

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    setLoading(true);
    setError(false);
    try {
      const [healthRes, clusterRes, dnaRes, alertRes, clusterDriftRes, driftTrendRes, dbHealthRes] = await Promise.all([
        API.get('/health'),
        API.get('/clusters'),
        API.get('/behavioral-dna'),
        API.get('/drift-reports'),
        API.get('/cluster-drift'),
        API.get('/drift-trends'),
        API.get('/system/database-status')
      ]);

      setData({
        health: healthRes.data || { health_score: 0, total_traces: 0, clusters_found: 0, drift_alerts: 0 },
        clusters: clusterRes.data.clusters || [],
        dna: dnaRes.data.dna || [],
        alerts: alertRes.data.reports || [],
        clusterDrifts: clusterDriftRes.data || [],
        driftTrends: driftTrendRes.data || [],
        dbHealth: dbHealthRes.data || { engine: "Unknown", database_name: "Unknown", database_size_mb: 0.0, index_health: "Unknown", status: "Unknown" }
      });
    } catch (err) {
      console.error("Dashboard fetch error:", err);
      setError(true);
    } finally {
      setLoading(false);
    }
  };

  const handleRefreshPipeline = async () => {
    setLoading(true);
    try {
      await API.post('/pipeline/run');
      await fetchDashboardData();
    } catch (err) {
      console.error("Pipeline run error:", err);
      setLoading(false);
    }
  };

  if (loading) {
    return <div className="h-full flex items-center justify-center text-slate-400 font-medium animate-pulse">Syncing with Command Center...</div>;
  }

  if (error) {
    return (
      <div className="h-full flex flex-col items-center justify-center gap-4 text-slate-500">
        <p className="text-rose-400 font-semibold">Backend not reachable. Make sure the server is running.</p>
        <button onClick={fetchDashboardData} className="glass-inner hover:bg-white/10 text-white px-5 py-2.5 rounded-full text-sm font-semibold transition-colors">Retry</button>
      </div>
    );
  }

  const activeAlerts = data.health.drift_alerts || 0;

  return (
    <div className="space-y-8 pb-12">
      <div className="flex justify-between items-end">
        <div>
          <h1 className="text-4xl font-black tracking-tight text-white flex items-center gap-3">
            <Activity className="w-8 h-8 text-cyan-400" />
            Command Center
          </h1>
          <p className="text-slate-400 mt-2 text-sm font-medium">Real-time overview of your AI's behavioral health.</p>
        </div>
        <motion.button 
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          onClick={handleRefreshPipeline}
          className="bg-white/10 hover:bg-white/20 border border-white/20 text-white px-6 py-2.5 rounded-full text-sm font-bold transition-colors shadow-lg shadow-black/20"
        >
          Run Full Pipeline
        </motion.button>
      </div>

      {/* KPI Row (VisionOS Style Widgets) */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-5">
        <motion.div whileHover={{ y: -5 }} className="glass-card-strong rounded-3xl p-6 relative overflow-hidden group">
          <div className="absolute top-0 right-0 w-32 h-32 bg-fuchsia-500/20 rounded-full blur-3xl -mr-10 -mt-10 transition-transform group-hover:scale-150"></div>
          <div className="flex justify-between items-start relative z-10">
            <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">Total Traces</p>
            <div className="p-2 rounded-xl bg-white/5 border border-white/10"><Activity className="w-4 h-4 text-fuchsia-400" /></div>
          </div>
          <p className="text-5xl font-black mt-4 text-white relative z-10">{data.health.total_traces}</p>
          <p className="mt-2 text-xs text-slate-400 font-medium relative z-10">Monitored queries</p>
        </motion.div>

        <motion.div whileHover={{ y: -5 }} className="glass-card-strong rounded-3xl p-6 relative overflow-hidden group">
          <div className="absolute top-0 right-0 w-32 h-32 bg-indigo-500/20 rounded-full blur-3xl -mr-10 -mt-10 transition-transform group-hover:scale-150"></div>
          <div className="flex justify-between items-start relative z-10">
            <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">Active Clusters</p>
            <div className="p-2 rounded-xl bg-white/5 border border-white/10"><Network className="w-4 h-4 text-indigo-400" /></div>
          </div>
          <p className="text-5xl font-black mt-4 text-white relative z-10">{data.health.clusters_found}</p>
          <p className="mt-2 text-xs text-slate-400 font-medium relative z-10">Behavioral segments</p>
        </motion.div>

        <motion.div whileHover={{ y: -5 }} className="glass-card-strong rounded-3xl p-6 relative overflow-hidden group">
          <div className="absolute top-0 right-0 w-32 h-32 bg-rose-500/20 rounded-full blur-3xl -mr-10 -mt-10 transition-transform group-hover:scale-150"></div>
          <div className="flex justify-between items-start relative z-10">
            <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">Drift Alerts</p>
            <div className="p-2 rounded-xl bg-white/5 border border-white/10"><ShieldAlert className="w-4 h-4 text-rose-400" /></div>
          </div>
          <p className="text-5xl font-black mt-4 text-white relative z-10">{activeAlerts}</p>
          <div className="flex items-center gap-1 mt-2 text-xs font-bold relative z-10">
            {activeAlerts > 0 ? <><TrendingDown className="w-3.5 h-3.5 text-rose-400" /> <span className="text-rose-400">Action Required</span></> : <span className="text-emerald-400">All clear</span>}
          </div>
        </motion.div>

        <motion.div whileHover={{ y: -5 }} className="glass-card-strong rounded-3xl p-6 relative overflow-hidden group">
          <div className="absolute top-0 right-0 w-32 h-32 bg-amber-500/20 rounded-full blur-3xl -mr-10 -mt-10 transition-transform group-hover:scale-150"></div>
          <div className="flex justify-between items-start relative z-10">
            <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">Highest Drift</p>
            <div className="p-2 rounded-xl bg-white/5 border border-white/10"><TrendingUp className="w-4 h-4 text-amber-400" /></div>
          </div>
          <p className="text-2xl font-black mt-6 text-white capitalize truncate relative z-10">
            {data.clusterDrifts && data.clusterDrifts.length > 0 ? data.clusterDrifts[0].category : "None"}
          </p>
          <p className="mt-2 text-xs text-amber-400 font-bold relative z-10">
            {data.clusterDrifts && data.clusterDrifts.length > 0 ? `${data.clusterDrifts[0].avg_drift}% avg drift` : "No drift detected"}
          </p>
        </motion.div>
      </div>

      {/* Database Health Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-5">
        <div className="glass-card rounded-3xl p-6 col-span-1 md:col-span-4 flex flex-wrap gap-6 items-center justify-between border-t-2 border-emerald-500/20">
          <div className="flex items-center gap-4">
            <div className={`p-3 rounded-xl ${data.dbHealth.status === 'Connected' ? 'bg-emerald-500/10 text-emerald-400' : 'bg-rose-500/10 text-rose-400'}`}>
              <Network className="w-6 h-6" />
            </div>
            <div>
              <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">Database Status</p>
              <p className="text-xl font-black text-white">{data.dbHealth.status}</p>
            </div>
          </div>
          
          <div>
             <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">Engine</p>
             <p className="text-lg font-black text-indigo-300 capitalize">{data.dbHealth.engine}</p>
          </div>

          <div>
             <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">Storage Size</p>
             <p className="text-lg font-black text-slate-200">{data.dbHealth.database_size_mb} MB</p>
          </div>

          <div>
             <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">Index Health</p>
             <p className={`text-lg font-black ${data.dbHealth.index_health?.includes('Production') ? 'text-emerald-400' : 'text-amber-400'}`}>
               {data.dbHealth.index_health}
             </p>
          </div>
        </div>
      </div>

      {/* Main Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Trend Area Chart */}
        <div className="col-span-2 glass-card rounded-3xl p-6 lg:p-8">
          <h2 className="text-xl font-black text-white mb-6">Drift Score Over Time</h2>
          <div className="h-[320px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.driftTrends} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorDrift" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#22d3ee" stopOpacity={0.4}/>
                    <stop offset="95%" stopColor="#22d3ee" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                <XAxis dataKey="timestamp" stroke="#64748b" tick={{fill: '#94a3b8', fontSize: 12}} tickLine={false} axisLine={false} />
                <YAxis stroke="#64748b" tick={{fill: '#94a3b8', fontSize: 12}} tickLine={false} axisLine={false} domain={[0, 100]} />
                <Tooltip 
                  contentStyle={{ background: 'rgba(15,23,42,0.9)', backdropFilter: 'blur(16px)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '16px', boxShadow: '0 10px 30px rgba(0,0,0,0.5)', color: '#fff' }}
                  itemStyle={{ color: '#22d3ee', fontWeight: 'bold' }}
                />
                <Area type="monotone" dataKey="drift_score" stroke="#22d3ee" strokeWidth={3} fillOpacity={1} fill="url(#colorDrift)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Mini DNA Radar */}
        <div className="glass-card rounded-3xl p-6 lg:p-8 flex flex-col">
          <h2 className="text-xl font-black text-white mb-1">Behavioral DNA</h2>
          <p className="text-xs text-slate-400 mb-4 font-medium">Current fingerprint signature</p>
          <div className="flex-1 min-h-[250px]">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart cx="50%" cy="50%" outerRadius="65%" data={data.dna}>
                <PolarGrid stroke="rgba(255,255,255,0.1)" />
                <PolarAngleAxis dataKey="subject" tick={{ fill: '#94a3b8', fontSize: 11, fontWeight: 600 }} />
                <PolarRadiusAxis angle={30} domain={[0, 100]} tick={false} axisLine={false} />
                <Radar name="Current" dataKey="current" stroke="#818cf8" strokeWidth={2} fill="#818cf8" fillOpacity={0.3} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Bottom Row - Clusters & Alerts Feed */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Top Drifting Clusters */}
        <div className="glass-card rounded-3xl p-6 lg:p-8">
          <h2 className="text-xl font-black text-white mb-6">Top Drifting Clusters</h2>
          
          {(!data.clusterDrifts || data.clusterDrifts.length === 0) ? (
            <div className="text-center py-10 text-slate-500 text-sm font-medium">No cluster drift data available.</div>
          ) : (
            <div className="space-y-3">
              {data.clusterDrifts.slice(0, 5).map((cd, i) => (
                <motion.div whileHover={{ x: 5 }} key={i} className="p-4 rounded-2xl glass-inner hover:bg-white/5 transition-colors border border-white/5 flex flex-col gap-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full flex items-center justify-center bg-white/5 border border-white/10 text-sm shadow-inner">
                        {cd.status === 'HIGH_DRIFT' ? '🔴' : cd.status === 'MEDIUM_DRIFT' ? '🟡' : '🟢'}
                      </div>
                      <h4 className="font-bold text-slate-200 capitalize tracking-wide">{cd.category}</h4>
                    </div>
                    <span className={`font-black text-lg ${
                      cd.status === 'HIGH_DRIFT' ? 'text-rose-400 drop-shadow-[0_0_8px_rgba(251,113,133,0.5)]' 
                      : cd.status === 'MEDIUM_DRIFT' ? 'text-amber-400 drop-shadow-[0_0_8px_rgba(251,191,36,0.5)]' 
                      : 'text-emerald-400 drop-shadow-[0_0_8px_rgba(52,211,153,0.5)]'
                    }`}>
                      {cd.avg_drift}%
                    </span>
                  </div>
                  <div className="flex gap-6 border-t border-white/5 pt-3">
                    <div>
                      <p className="text-[9px] text-slate-500 font-bold uppercase">Avg Drift</p>
                      <p className="text-sm font-bold text-slate-300">{cd.avg_drift}%</p>
                    </div>
                    <div>
                      <p className="text-[9px] text-slate-500 font-bold uppercase">Threshold</p>
                      <p className="text-sm font-bold text-slate-300">{cd.current_threshold ?? 20}%</p>
                    </div>
                    <div>
                      <p className="text-[9px] text-slate-500 font-bold uppercase">P90 Drift</p>
                      <p className="text-sm font-bold text-slate-300">{cd.p90_drift ?? 0}%</p>
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </div>

        {/* Alerts Feed */}
        <div className="glass-card rounded-3xl p-6 lg:p-8">
          <h2 className="text-xl font-black text-white mb-6">Recent Drift Events</h2>
          
          {data.alerts.length === 0 ? (
            <div className="text-center py-10 text-slate-500 text-sm font-medium">No recent drift events detected.</div>
          ) : (
            <div className="space-y-3">
              {data.alerts.slice(0, 5).map((alert) => (
                <motion.div whileHover={{ x: 5 }} key={alert.id} className="flex items-center justify-between p-4 rounded-2xl glass-inner hover:bg-white/5 transition-colors border border-white/5">
                  <div className="flex items-center gap-4">
                    <div className={`w-3 h-3 rounded-full shadow-[0_0_10px_currentColor] ${alert.severity === 'HIGH' ? 'bg-rose-500 text-rose-500' : 'bg-amber-500 text-amber-500'}`}></div>
                    <div>
                      <h4 className="font-bold text-slate-200 tracking-wide">{alert.metric} Degradation</h4>
                      <p className="text-xs text-slate-400 mt-0.5">{alert.timestamp}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 text-sm font-bold bg-white/5 px-3 py-1.5 rounded-lg border border-white/10">
                    <span className="text-slate-400">{alert.old_value}</span>
                    <span className="text-slate-500">→</span>
                    <span className={alert.severity === 'HIGH' ? 'text-rose-400' : 'text-amber-400'}>{alert.new_value}</span>
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </div>
      </div>

    </div>
  );
}
