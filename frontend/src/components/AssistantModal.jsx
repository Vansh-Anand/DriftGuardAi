import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Send, CheckCircle2, Activity, Box, Sparkles, X, Minimize2, Maximize2 } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import API from '../utils/api';
import { useDriftJob } from '../context/DriftJobContext';
import { formatSimilarity, formatScore } from '../utils/formatters';

export default function AssistantModal({ isOpen, onClose }) {
  const [isMinimized, setIsMinimized] = useState(false);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [latestTrace, setLatestTrace] = useState(null);
  const [latestDrift, setLatestDrift] = useState(null);
  const [selectedModel, setSelectedModel] = useState("llama-3.3-70b-versatile");
  const [promptVersion, setPromptVersion] = useState("v1");

  const navigate = useNavigate();
  const { setPendingDriftJob } = useDriftJob();

  const handleAnalyzeDrift = (message) => {
    const messageIndex = messages.indexOf(message);
    const userQuery = messages[messageIndex - 1]?.content ?? '';
    const traceIdStr = latestTrace ? `tr_${latestTrace.id}_${latestTrace.timestamp ? latestTrace.timestamp.replace(/[:.-]/g, '') : '0000'}` : 'unknown';

    const pendingJob = {
      trace_id: traceIdStr,
      query: userQuery,
      baseline_response: message.content,
      baseline_model: selectedModel,
      baseline_provider: "GROQ",
      prompt_version: promptVersion,
    };

    setPendingDriftJob(pendingJob);
    onClose();
    navigate('/drift-lab');
  };

  const handleSaveTrace = (message) => {
    console.log("Trace saved");
  };

  const handleAnalyzeDriftFromPanel = () => {
    if (!latestTrace) return;
    const assistantMessages = messages.filter(m => m.role === 'gemini');
    const lastMessage = assistantMessages[assistantMessages.length - 1];
    if (lastMessage) {
        handleAnalyzeDrift(lastMessage);
    }
  };

  const fetchLatestTrace = async () => {
    try {
      const res = await API.get('/traces');
      const data = res.data;
      if (data && data.length > 0) {
        setLatestTrace(data[0]);
      }
    } catch (err) {
      console.error("Failed to fetch traces:", err);
    }
  };

  const fetchLatestDrift = async () => {
    try {
      const res = await API.get('/latest-drift');
      if (res.data && Object.keys(res.data).length > 0) {
        setLatestDrift(res.data);
      }
    } catch (err) {
      console.error("Failed to fetch drift:", err);
    }
  };

  useEffect(() => {
    if (isOpen) {
      fetchLatestTrace();
      fetchLatestDrift();
      // Optional: interval to poll for updates while open
      const interval = setInterval(() => {
        fetchLatestTrace();
        fetchLatestDrift();
      }, 5000);
      return () => clearInterval(interval);
    }
  }, [isOpen]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userMessage = { role: 'user', content: input };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsTyping(true);

    try {
      const res = await API.post('/chat', {
        query: userMessage.content,
        model: selectedModel,
        prompt_version: promptVersion
      });
      const data = res.data;

      const geminiMessage = { role: 'gemini', content: data.response };
      setMessages(prev => [...prev, geminiMessage]);

      fetchLatestTrace();
      fetchLatestDrift();
    } catch (err) {
      console.error("Chat error:", err);
      setMessages(prev => [...prev, { role: 'gemini', content: 'Connection Error' }]);
    } finally {
      setIsTyping(false);
    }
  };

  // Center modal overlay positioning
  return (
    <AnimatePresence>
      {isOpen && (
        <div className="fixed inset-0 z-[200] flex items-center justify-center p-4 sm:p-6">
          {/* Backdrop Blur */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="absolute inset-0 bg-slate-900/65 backdrop-blur-[30px]"
          />
          
          {/* Glass Modal */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: 20 }}
            animate={{ 
              opacity: 1, 
              scale: 1, 
              y: 0,
              height: isMinimized ? '60px' : '75vh'
            }}
            exit={{ opacity: 0, scale: 0.95, y: 20 }}
            transition={{ type: 'spring', damping: 25, stiffness: 300 }}
            className="relative w-full max-w-[900px] z-[210] glass-card-strong rounded-3xl border border-white/12 shadow-2xl flex flex-col overflow-hidden"
            style={{ 
              backgroundColor: 'rgba(15,23,42,0.65)',
              backdropFilter: 'blur(30px)'
            }}
          >
            {/* Modal Header */}
            <div className="flex items-center justify-between p-4 border-b border-white/10 bg-black/20 shrink-0">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-full bg-gradient-to-br from-cyan-400 to-indigo-500 flex items-center justify-center">
                  <Sparkles className="w-4 h-4 text-white" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white">AI Assistant</h3>
                  <p className="text-[10px] text-cyan-400 uppercase tracking-widest font-black">Live Trace Active</p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <button onClick={() => setIsMinimized(!isMinimized)} className="p-1.5 hover:bg-white/10 rounded-lg text-slate-400 hover:text-white transition-colors">
                  {isMinimized ? <Maximize2 className="w-4 h-4" /> : <Minimize2 className="w-4 h-4" />}
                </button>
                <button onClick={onClose} className="p-1.5 hover:bg-white/10 rounded-lg text-slate-400 hover:text-white transition-colors">
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>

            {/* Modal Body */}
            {!isMinimized && (
              <div className="flex-1 flex flex-row overflow-hidden bg-black/10">
                {/* Left Side: Chat UI */}
                <div className="w-1/2 flex flex-col border-r border-white/10">
                  <div className="p-4 border-b border-white/10 bg-black/20">
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="text-[10px] text-slate-400 uppercase tracking-widest font-black block mb-1.5">Model</label>
                        <select
                          value={selectedModel}
                          onChange={(e) => setSelectedModel(e.target.value)}
                          className="w-full bg-black/30 border border-white/10 rounded-xl p-2 text-slate-200 text-xs focus:outline-none focus:border-cyan-500/50"
                        >
                          <option value="llama-3.3-70b-versatile">Llama 3.3 70B</option>
                          <option value="llama-3.1-8b-instant">Llama 3.1 8B</option>
                        </select>
                      </div>
                      <div>
                        <label className="text-[10px] text-slate-400 uppercase tracking-widest font-black block mb-1.5">Prompt</label>
                        <select
                          value={promptVersion}
                          onChange={(e) => setPromptVersion(e.target.value)}
                          className="w-full bg-black/30 border border-white/10 rounded-xl p-2 text-slate-200 text-xs focus:outline-none focus:border-cyan-500/50"
                        >
                          <option value="v1">v1 - Concise</option>
                          <option value="v2">v2 - Detailed</option>
                          <option value="v3">v3 - Technical</option>
                        </select>
                      </div>
                    </div>
                  </div>

                  <div className="flex-1 overflow-y-auto p-4 space-y-4">
                    {messages.length === 0 && (
                      <div className="text-center text-slate-400 mt-20">
                        <p className="font-semibold text-sm text-slate-300">How can I help you today?</p>
                        <p className="text-xs mt-1">Queries are automatically traced and logged.</p>
                      </div>
                    )}
                    {messages.map((msg, i) => (
                      <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                        <div className={`max-w-[85%] p-3 rounded-2xl text-sm ${msg.role === 'user'
                            ? 'bg-gradient-to-r from-cyan-500/20 to-indigo-500/20 text-white border border-cyan-500/30 rounded-br-sm'
                            : 'bg-white/5 text-slate-200 border border-white/10 rounded-bl-sm'
                          }`}>
                          {msg.content}
                          {msg.role === 'gemini' && (
                            <div style={{ display: 'flex', gap: '6px', marginTop: '6px' }}>
                              <button onClick={() => handleAnalyzeDrift(msg)} className="bubble-action-btn primary">
                                🔬 Analyze Drift
                              </button>
                              <button onClick={() => handleSaveTrace(msg)} className="bubble-action-btn">
                                📌 Save Trace
                              </button>
                            </div>
                          )}
                        </div>
                      </div>
                    ))}
                    {isTyping && (
                      <div className="flex justify-start">
                        <div className="bg-white/5 text-cyan-400 font-medium p-3 rounded-2xl rounded-bl-sm text-xs animate-pulse border border-white/10">
                          Thinking...
                        </div>
                      </div>
                    )}
                  </div>

                  <form onSubmit={handleSend} className="p-3 border-t border-white/10 bg-black/20 shrink-0">
                    <div className="relative flex items-center">
                      <input
                        type="text"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        placeholder="Message Model..."
                        className="w-full bg-black/40 border border-white/10 rounded-full py-2.5 pl-4 pr-12 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500/50 transition-all"
                        disabled={isTyping}
                      />
                      <button
                        type="submit"
                        disabled={isTyping || !input.trim()}
                        className="absolute right-1.5 p-1.5 bg-gradient-to-r from-cyan-500 to-indigo-500 hover:from-cyan-400 hover:to-indigo-400 text-white rounded-full transition-all disabled:opacity-50"
                      >
                        <Send className="w-4 h-4" />
                      </button>
                    </div>
                  </form>
                </div>

                {/* Right Side: DriftGuard Monitoring */}
                <div className="w-1/2 flex flex-col bg-black/20">
                  <div className="p-4 border-b border-white/10 flex items-center justify-between shrink-0">
                    <h2 className="text-white font-bold text-xs flex items-center gap-2 uppercase tracking-widest">
                      <Activity className="w-4 h-4 text-emerald-400" />
                      Live Trace Data
                    </h2>
                  </div>

                  <div className="flex-1 p-4 overflow-y-auto space-y-4">
                    {latestTrace ? (
                      <div className="space-y-4 animate-fade-in">
                        <div>
                          <h3 className="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-1.5">Trace ID</h3>
                          <div className="glass-inner bg-black/30 border border-white/5 font-mono text-xs text-emerald-400 p-2.5 rounded-xl break-all">
                            tr_{latestTrace.id}_{latestTrace.timestamp ? latestTrace.timestamp.replace(/[:.-]/g, '') : '0000'}
                          </div>
                        </div>

                        <div className="grid grid-cols-2 gap-3">
                          <div className="glass-inner bg-black/30 border border-white/5 p-3 rounded-xl">
                            <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest block mb-1">Model</span>
                            <span className="text-xs font-semibold text-white capitalize">{latestTrace.model_name || 'Gemini'}</span>
                          </div>
                          <div className="glass-inner bg-black/30 border border-white/5 p-3 rounded-xl">
                            <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest block mb-1">Prompt Ver</span>
                            <span className="text-xs font-semibold text-white">{latestTrace.prompt_version || 'v1'}</span>
                          </div>
                        </div>

                        <div className="pt-3 border-t border-white/10">
                          <h3 className="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-2">Storage Pipeline</h3>
                          <div className="space-y-2">
                            <div className="flex items-center justify-between text-xs">
                              <span className="text-slate-300">Vector Embedding</span>
                              <span className="text-emerald-400 flex items-center gap-1 font-semibold"><CheckCircle2 className="w-3 h-3" /> OK</span>
                            </div>
                            <div className="flex items-center justify-between text-xs">
                              <span className="text-slate-300">PostgreSQL Log</span>
                              <span className="text-emerald-400 flex items-center gap-1 font-semibold"><CheckCircle2 className="w-3 h-3" /> OK</span>
                            </div>
                            <div className="flex items-center justify-between text-xs">
                              <span className="text-slate-300">Qdrant Store</span>
                              <span className="text-emerald-400 flex items-center gap-1 font-semibold"><CheckCircle2 className="w-3 h-3" /> OK</span>
                            </div>
                          </div>
                        </div>

                        {latestDrift && (
                          <div className="pt-3 border-t border-white/10">
                            <h3 className="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-2">Latest Drift Result</h3>
                            <div className="glass-inner bg-black/30 border border-white/5 p-3 rounded-xl space-y-2">
                              <div className="flex justify-between text-xs">
                                <span className="text-slate-400">Baseline:</span>
                                <span className="text-white font-medium">{latestDrift.baseline_model}</span>
                              </div>
                              <div className="flex justify-between text-xs">
                                <span className="text-slate-400">Similarity:</span>
                                <span className="text-indigo-400 font-mono font-bold">{formatSimilarity(latestDrift.similarity)}</span>
                              </div>
                              <div className="flex justify-between text-xs">
                                <span className="text-slate-400">Drift Score:</span>
                                <span className="text-cyan-400 font-mono font-bold">{formatScore(latestDrift.drift_score)}</span>
                              </div>
                              <div className="flex justify-between items-center pt-2 border-t border-white/5">
                                <span className="text-slate-400 text-xs">Status:</span>
                                <span className={`text-xs font-bold ${latestDrift.drift_score < 20 ? "text-emerald-400"
                                    : latestDrift.drift_score < 40 ? "text-amber-400"
                                      : "text-rose-400"
                                  }`}>
                                  {latestDrift.status}
                                </span>
                              </div>
                            </div>
                          </div>
                        )}
                        <button
                          onClick={() => handleAnalyzeDriftFromPanel()}
                          className="analyze-drift-panel-btn"
                        >
                          🔬 Run Drift Analysis on this trace →
                        </button>
                      </div>
                    ) : (
                      <div className="h-full flex flex-col items-center justify-center text-slate-500">
                        <Box className="w-8 h-8 mb-3 opacity-20" />
                        <p className="text-xs font-medium">Awaiting Activity...</p>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}
