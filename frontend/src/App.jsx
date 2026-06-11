import React, { useState } from 'react';
import { BrowserRouter as Router, Routes, Route, Link, useLocation, Navigate } from 'react-router-dom';
import { DriftJobProvider } from './context/DriftJobContext';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  LayoutDashboard, 
  Activity, 
  Network, 
  AlertTriangle, 
  Target,
  Box,
  FlaskConical,
  Beaker,
  Sparkles
} from 'lucide-react';

import Dashboard from './pages/Dashboard';
import TraceExplorer from './pages/TraceExplorer';
import BehavioralDNA from './pages/BehavioralDNA';
import Clusters from './pages/Clusters';
import Benchmarks from './pages/Benchmarks';
import Evaluations from './pages/Evaluations';
import DriftReports from './pages/DriftReports';
import RootCause from './pages/RootCause';
import Architecture from './pages/Architecture';
import Settings from './pages/Settings';
import ExperimentHistory from './pages/ExperimentHistory';
import DriftLab from './pages/DriftLab';
import ValidationLab from './pages/ValidationLab';
import AssistantModal from './components/AssistantModal';

const navItems = [
  { name: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
  { name: 'Explorer', path: '/trace-explorer', icon: Activity },
  { name: 'Clusters', path: '/clusters', icon: Network },
  { name: 'Drift Lab', path: '/drift-lab', icon: FlaskConical },
  { name: 'Incidents', path: '/drift-reports', icon: AlertTriangle },
  { name: 'Root Cause', path: '/root-cause', icon: Target },
  { name: 'History', path: '/experiment-history', icon: Box },
  { name: 'Validation Lab', path: '/validation-lab', icon: Beaker },
];

function TopNavLayout({ children, isAssistantOpen, setAssistantOpen }) {
  const location = useLocation();

  return (
    <div className="flex flex-col min-h-screen font-sans relative overflow-hidden bg-[#0B0F19] text-slate-200">
      {/* Animated dark liquid glass background blobs with more complex intersections */}
      <div className="fixed inset-0 z-0 pointer-events-none overflow-hidden bg-[#080C14]">
        <div className="absolute top-[-10%] left-[-10%] w-[800px] h-[800px] rounded-full bg-cyan-600/15 blur-[120px] animate-blob mix-blend-screen" />
        <div className="absolute top-[20%] right-[-15%] w-[900px] h-[900px] rounded-full bg-indigo-600/15 blur-[140px] animate-blob-delay-2 mix-blend-screen" />
        <div className="absolute bottom-[-20%] left-[20%] w-[850px] h-[850px] rounded-full bg-blue-600/15 blur-[130px] animate-blob-delay-3 mix-blend-screen" />
        <div className="absolute top-[50%] left-[-10%] w-[600px] h-[600px] rounded-full bg-purple-600/10 blur-[100px] animate-blob-delay-2 mix-blend-screen" />
        <div className="absolute bottom-[10%] right-[10%] w-[500px] h-[500px] rounded-full bg-emerald-600/10 blur-[100px] animate-blob mix-blend-screen" />
      </div>

      {/* Floating Top Navigation (Apple VisionOS / Linear style) */}
      <header className="fixed top-6 left-1/2 -translate-x-1/2 z-50 w-auto px-2 py-2 glass-nav rounded-[28px] flex items-center shadow-2xl shadow-black/50 border border-white/10">
        <div className="flex items-center gap-2 px-3 mr-4 border-r border-white/10">
          <div className="w-8 h-8 rounded-full bg-gradient-to-br from-cyan-400 to-indigo-500 flex items-center justify-center font-bold text-white text-[11px] shadow-lg shadow-cyan-500/20 shrink-0">
            DG
          </div>
        </div>
        
        <nav className="flex items-center gap-1 px-2">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = location.pathname.startsWith(item.path);
            return (
              <Link
                key={item.name}
                to={item.path}
                className={`relative flex items-center gap-2 px-4 py-2 rounded-full text-[13px] font-medium transition-colors duration-300 ${
                  isActive 
                    ? 'text-white drop-shadow-[0_0_8px_rgba(255,255,255,0.4)]' 
                    : 'text-slate-300 hover:text-white hover:bg-white/10'
                }`}
              >
                {isActive && (
                  <motion.div
                    layoutId="active-pill"
                    className="absolute inset-0 bg-white/10 rounded-full border border-white/10 shadow-[0_0_15px_rgba(255,255,255,0.05)]"
                    transition={{ type: "spring", stiffness: 350, damping: 30 }}
                  />
                )}
                <Icon className={`w-[15px] h-[15px] relative z-10 transition-transform ${isActive ? 'scale-110 text-cyan-400' : ''}`} />
                <span className="relative z-10">{item.name}</span>
              </Link>
            );
          })}
        </nav>
      </header>

      {/* Main Content Container */}
      <main className="flex-1 overflow-y-auto pt-28 pb-12 px-8 z-10 relative">
        <div className="max-w-7xl mx-auto h-full">
          <AnimatePresence mode="wait">
            <motion.div
              key={location.pathname}
              initial={{ opacity: 0, y: 15, scale: 0.99 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: -15, scale: 0.99 }}
              transition={{ duration: 0.3, ease: "easeOut" }}
              className="h-full"
            >
              {children}
            </motion.div>
          </AnimatePresence>
        </div>
      </main>

      {/* Floating Toggle Button */}
      <motion.button
        whileHover={{ scale: 1.05 }}
        whileTap={{ scale: 0.95 }}
        onClick={() => setAssistantOpen(true)}
        className="fixed bottom-8 right-8 z-[100] w-14 h-14 rounded-full bg-gradient-to-r from-cyan-500 to-indigo-500 shadow-xl shadow-cyan-500/30 flex items-center justify-center text-white focus:outline-none hover:shadow-cyan-500/50 transition-shadow"
      >
        <Sparkles className="w-6 h-6" />
      </motion.button>

      <AssistantModal isOpen={isAssistantOpen} onClose={() => setAssistantOpen(false)} />
    </div>
  );
}

function App() {
  const [isAssistantOpen, setAssistantOpen] = useState(false);

  return (
    <DriftJobProvider>
      <Router>
        <TopNavLayout isAssistantOpen={isAssistantOpen} setAssistantOpen={setAssistantOpen}>
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/trace-explorer" element={<TraceExplorer />} />
          <Route path="/behavioral-dna" element={<BehavioralDNA />} />
          <Route path="/clusters" element={<Clusters />} />
          <Route path="/benchmarks" element={<Benchmarks />} />
          <Route path="/evaluations" element={<Evaluations />} />
          <Route path="/drift-reports" element={<DriftReports />} />
          <Route path="/drift-lab" element={<DriftLab />} />
          <Route path="/root-cause" element={<RootCause />} />
          <Route path="/experiment-history" element={<ExperimentHistory />} />
          <Route path="/validation-lab" element={<ValidationLab />} />
          <Route path="/architecture" element={<Architecture />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </TopNavLayout>
      </Router>
    </DriftJobProvider>
  );
}

export default App;

