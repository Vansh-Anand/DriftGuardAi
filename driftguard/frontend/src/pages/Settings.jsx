import React from 'react';
import { Settings as SettingsIcon } from 'lucide-react';

export default function Settings() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight text-slate-800 flex items-center gap-3">
          <SettingsIcon className="w-8 h-8 text-slate-500" />
          Settings
        </h1>
        <p className="text-slate-500 mt-1.5 text-sm">Configure connection strings, API tokens, thresholds, and alert targets.</p>
      </div>

      <div className="glass-card rounded-2xl p-8 max-w-2xl">
        <h2 className="text-lg font-bold text-slate-800 mb-6">Configuration</h2>
        
        <div className="space-y-5">
          <div>
            <label className="text-sm font-semibold text-slate-500 block mb-1.5">Groq API Key</label>
            <input 
              type="password" 
              placeholder="gsk_..." 
              className="w-full bg-white/50 border border-white/40 rounded-xl p-3 text-sm text-slate-700 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-300 transition-all"
            />
          </div>
          <div>
            <label className="text-sm font-semibold text-slate-500 block mb-1.5">Drift Alert Threshold (%)</label>
            <input 
              type="number" 
              defaultValue={30}
              className="w-full bg-white/50 border border-white/40 rounded-xl p-3 text-sm text-slate-700 focus:outline-none focus:ring-2 focus:ring-indigo-300 transition-all"
            />
          </div>
          <div>
            <label className="text-sm font-semibold text-slate-500 block mb-1.5">Default Model</label>
            <select className="w-full bg-white/50 border border-white/40 rounded-xl p-3 text-sm text-slate-700 focus:outline-none focus:ring-2 focus:ring-indigo-300 transition-all">
              <option>llama-3.3-70b-versatile</option>
              <option>llama-3.1-8b-instant</option>
            </select>
          </div>
          <button className="bg-slate-800 hover:bg-slate-700 text-white px-6 py-2.5 rounded-full text-sm font-semibold transition-all shadow-lg shadow-slate-800/15 mt-2">
            Save Changes
          </button>
        </div>
      </div>
    </div>
  );
}
