import React, { useState, useEffect } from 'react';
import { Settings as SettingsIcon } from 'lucide-react';

const PROVIDERS = {
  GROQ: {
    name: 'Groq',
    models: ['llama-3.3-70b-versatile', 'llama-3.1-8b-instant', 'mixtral-8x7b-32768'],
    keyName: 'groq_api_key'
  },
  OPENAI: {
    name: 'OpenAI',
    models: ['gpt-4o', 'gpt-4-turbo', 'gpt-3.5-turbo'],
    keyName: 'openai_api_key'
  },
  ANTHROPIC: {
    name: 'Anthropic',
    models: ['claude-3-5-sonnet-latest', 'claude-3-opus-20240229', 'claude-3-haiku-20240307'],
    keyName: 'anthropic_api_key'
  },
  GEMINI: {
    name: 'Gemini',
    models: ['gemini-2.0-flash', 'gemini-1.5-pro', 'gemini-1.5-flash'],
    keyName: 'gemini_api_key'
  },
  OLLAMA: {
    name: 'Ollama',
    models: ['llama3', 'mistral', 'gemma'],
    keyName: 'ollama_api_key'
  }
};

export default function Settings() {
  const [provider, setProvider] = useState('GROQ');
  const [model, setModel] = useState('');
  const [apiKey, setApiKey] = useState('');
  const [threshold, setThreshold] = useState(30);
  const [isSaving, setIsSaving] = useState(false);
  
  useEffect(() => {
    fetch('http://127.0.0.1:8000/settings')
      .then(res => res.json())
      .then(data => {
        setProvider(data.active_provider || 'GROQ');
        setModel(data.active_model || 'llama-3.3-70b-versatile');
        setThreshold(data.drift_alert_threshold || 30);
        
        // Load the key for the active provider
        const keyField = PROVIDERS[data.active_provider || 'GROQ'].keyName;
        setApiKey(data[keyField] || '');
      })
      .catch(err => console.error('Failed to load settings:', err));
  }, []);

  const handleProviderChange = (e) => {
    const newProvider = e.target.value;
    setProvider(newProvider);
    // Auto-select first model for the new provider
    setModel(PROVIDERS[newProvider].models[0]);
    setApiKey(''); // Clear API key field when switching providers for security/clarity
  };

  const saveSettings = async () => {
    setIsSaving(true);
    const keyField = PROVIDERS[provider].keyName;
    
    const payload = {
      active_provider: provider,
      active_model: model,
      drift_alert_threshold: parseFloat(threshold),
      [keyField]: apiKey || null
    };

    try {
      const res = await fetch('http://127.0.0.1:8000/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      if (res.ok) {
        alert('Settings saved successfully!');
      } else {
        alert('Failed to save settings.');
      }
    } catch (err) {
      console.error(err);
      alert('Error saving settings.');
    } finally {
      setIsSaving(false);
    }
  };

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
        <h2 className="text-lg font-bold text-slate-800 mb-6">LLM Provider Configuration</h2>
        
        <div className="space-y-5">
          <div>
            <label className="text-sm font-semibold text-slate-500 block mb-1.5">Active Provider</label>
            <select 
              value={provider}
              onChange={handleProviderChange}
              className="w-full bg-white/50 border border-white/40 rounded-xl p-3 text-sm text-slate-700 focus:outline-none focus:ring-2 focus:ring-indigo-300 transition-all"
            >
              {Object.keys(PROVIDERS).map(prov => (
                <option key={prov} value={prov}>{PROVIDERS[prov].name}</option>
              ))}
            </select>
          </div>
          
          <div>
            <label className="text-sm font-semibold text-slate-500 block mb-1.5">
              {PROVIDERS[provider]?.name} API Key
            </label>
            <input 
              type="password" 
              placeholder="Enter API Key..." 
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              className="w-full bg-white/50 border border-white/40 rounded-xl p-3 text-sm text-slate-700 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-300 transition-all"
            />
          </div>

          <div>
            <label className="text-sm font-semibold text-slate-500 block mb-1.5">Default Model</label>
            <select 
              value={model}
              onChange={(e) => setModel(e.target.value)}
              className="w-full bg-white/50 border border-white/40 rounded-xl p-3 text-sm text-slate-700 focus:outline-none focus:ring-2 focus:ring-indigo-300 transition-all"
            >
              {PROVIDERS[provider]?.models.map(m => (
                <option key={m} value={m}>{m}</option>
              ))}
            </select>
          </div>

          <hr className="border-slate-200 my-4" />

          <div>
            <label className="text-sm font-semibold text-slate-500 block mb-1.5">Drift Alert Threshold (%)</label>
            <input 
              type="number" 
              value={threshold}
              onChange={(e) => setThreshold(e.target.value)}
              className="w-full bg-white/50 border border-white/40 rounded-xl p-3 text-sm text-slate-700 focus:outline-none focus:ring-2 focus:ring-indigo-300 transition-all"
            />
          </div>
          
          <button 
            onClick={saveSettings}
            disabled={isSaving}
            className="bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-white px-6 py-2.5 rounded-full text-sm font-semibold transition-all shadow-lg shadow-slate-800/15 mt-2"
          >
            {isSaving ? 'Saving...' : 'Save Changes'}
          </button>
        </div>
      </div>
    </div>
  );
}
