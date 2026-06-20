"use client";

import React, { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "../context/AuthContext";
import { useCopilot } from "../context/CopilotContext";
import { UploadWizard } from "../components/UploadWizard";
import { Card } from "../components/Card";
import { api } from "../services/api";

interface DatasetMap {
  [id: string]: string;
}

export default function LandingPage() {
  const { token, activeWorkspace, projects, logout } = useAuth();
  const { analyses, fetchAnalyses, setSelectedProjectId, setSelectedAnalysisId } = useCopilot();
  const router = useRouter();
  
  // Local state
  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const [datasetNames, setDatasetNames] = useState<DatasetMap>({});
  const [loadingDatasets, setLoadingDatasets] = useState(false);
  const [localAnalyses, setLocalAnalyses] = useState<any[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(false);

  // Load analyses and datasets if logged in and active workspace exists
  useEffect(() => {
    if (token && activeWorkspace?.id) {
      loadHistoryAndDatasets(activeWorkspace.id);
    }
  }, [token, activeWorkspace]);

  const loadHistoryAndDatasets = async (workspaceId: string) => {
    setLoadingHistory(true);
    setLoadingDatasets(true);
    try {
      // 1. Fetch datasets to construct ID-to-Name map
      const datasetsRes = await api.get(`/api/ingestion/datasets?workspace_id=${workspaceId}`);
      const datasetList = Array.isArray(datasetsRes.data) ? datasetsRes.data : [];
      const mapping: DatasetMap = {};
      datasetList.forEach((d: any) => {
        mapping[d.id] = d.name;
      });
      setDatasetNames(mapping);
      setLoadingDatasets(false);

      // 2. Fetch history
      const historyRes = await api.get(`/api/process/history?workspace_id=${workspaceId}`);
      const historyList = Array.isArray(historyRes.data) ? historyRes.data : (historyRes.data?.data || []);
      setLocalAnalyses(historyList);
    } catch (err) {
      console.error("Failed loading landing page metrics", err);
    } finally {
      setLoadingHistory(false);
      setLoadingDatasets(false);
    }
  };

  const handleQuickOpen = (analysis: any) => {
    // Set context properties
    setSelectedProjectId(analysis.project_id);
    setSelectedAnalysisId(analysis.id);
    // Route to dashboard
    router.push("/dashboard");
  };

  const handleLaunchUpload = () => {
    if (!token) {
      router.push("/login");
    } else {
      setIsUploadOpen(true);
    }
  };

  // Format execution dates to human-readable strings
  const formatHumanDate = (dateString: string) => {
    try {
      const d = new Date(dateString);
      return d.toLocaleDateString("en-US", {
        month: "long",
        day: "numeric",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch (e) {
      return dateString;
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800 flex flex-col font-sans">
      
      {/* Premium Header */}
      <header className="sticky top-0 z-40 bg-white/80 backdrop-blur-md border-b border-slate-200/60 px-6 py-4 flex justify-between items-center">
        <div className="flex items-center space-x-3">
          <div className="w-8 h-8 rounded-lg bg-emerald-600 flex items-center justify-center text-white font-extrabold text-sm shadow-md shadow-emerald-500/20">
            S
          </div>
          <div>
            <span className="font-black text-slate-900 tracking-tight text-lg">Sustain<span className="text-emerald-600">OCPM</span></span>
            <span className="text-[10px] block text-slate-400 uppercase tracking-widest font-bold -mt-1">Grant Demonstration Portal</span>
          </div>
        </div>
        <nav className="flex items-center space-x-6">
          <button 
            onClick={() => router.push("/docs")} 
            className="text-sm font-semibold text-slate-500 hover:text-slate-900 transition-colors"
          >
            Documentation
          </button>
          {token ? (
            <div className="flex items-center space-x-4">
              <button 
                onClick={() => router.push("/dashboard")} 
                className="text-sm font-bold text-slate-800 hover:text-emerald-600 transition-colors"
              >
                Go to Dashboard
              </button>
              <button 
                onClick={logout} 
                className="text-xs bg-slate-100 hover:bg-slate-200 text-slate-600 font-bold px-3 py-1.5 rounded-lg transition-colors border border-slate-200/50"
              >
                Log Out
              </button>
            </div>
          ) : (
            <button 
              onClick={() => router.push("/login")} 
              className="text-sm bg-slate-900 hover:bg-slate-850 text-white font-bold px-4 py-2 rounded-xl transition-all shadow-md shadow-slate-950/10"
            >
              Sign In
            </button>
          )}
        </nav>
      </header>

      {/* Hero Section */}
      <section className="relative px-6 py-20 bg-slate-950 text-white overflow-hidden">
        {/* Glow Effects */}
        <div className="absolute top-0 right-0 w-[400px] h-[300px] bg-emerald-500/10 rounded-full blur-[120px] pointer-events-none" />
        <div className="absolute bottom-0 left-0 w-[300px] h-[300px] bg-blue-500/10 rounded-full blur-[100px] pointer-events-none" />
        
        <div className="max-w-4xl mx-auto text-center space-y-6 relative z-10">
          <div className="inline-flex items-center gap-2 px-3 py-1 bg-emerald-500/10 border border-emerald-500/30 rounded-full text-emerald-400 text-[10px] uppercase font-bold tracking-widest">
            <span className="w-1.5 h-1.5 bg-emerald-400 rounded-full animate-ping" />
            Sprint 2J Active Version
          </div>
          <h1 className="text-4xl md:text-5xl font-black tracking-tight leading-tight text-white">
            SustainOCPM
            <span className="block text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 to-blue-400 mt-2 font-extrabold text-2xl md:text-3xl">
              Carbon-Aware Process Mining
            </span>
          </h1>
          <p className="text-slate-400 text-sm md:text-base max-w-2xl mx-auto leading-relaxed">
            Continuous conformance checking, carbon attribution, and process optimization for sustainability-driven enterprises. Map transactional event logs to discover emissions bottlenecks in real time.
          </p>
          <div className="pt-6 flex flex-wrap justify-center gap-4">
            <button
              onClick={handleLaunchUpload}
              className="px-6 py-3 bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-extrabold rounded-xl transition-all shadow-lg shadow-emerald-600/20 transform hover:-translate-y-0.5 active:translate-y-0"
            >
              Launch Upload Wizard
            </button>
            <button
              onClick={() => router.push("/docs")}
              className="px-6 py-3 bg-slate-900 hover:bg-slate-800 text-slate-300 hover:text-white text-sm font-semibold rounded-xl transition-all border border-slate-800 shadow-md transform hover:-translate-y-0.5 active:translate-y-0"
            >
              Read Documentation
            </button>
          </div>
        </div>
      </section>

      <main className="max-w-6xl mx-auto px-6 py-16 space-y-20 flex-1 w-full">
        
        {/* Capabilities Grid */}
        <section className="space-y-8">
          <div className="text-center space-y-2">
            <h2 className="text-2xl font-black text-slate-900 tracking-tight">Platform Core Capabilities</h2>
            <p className="text-slate-500 text-xs max-w-md mx-auto">SustainOCPM unifies process compliance with ESG accounting standards under a single ledger.</p>
          </div>
          
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-5">
            {[
              {
                title: "Process Discovery",
                desc: "Discover operational workflows directly from raw event logs using inductive heuristics.",
                color: "border-emerald-100 bg-emerald-50/10 text-emerald-700",
                icon: "M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
              },
              {
                title: "Carbon Hotspots",
                desc: "Highlight high-emissions routes and attribute greenhouse gas weights to individual process steps.",
                color: "border-blue-100 bg-blue-50/10 text-blue-700",
                icon: "M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z M15 11a3 3 0 11-6 0 3 3 0 016 0z"
              },
              {
                title: "Conformance checking",
                desc: "Replay transaction logs against target reference models to isolate skips, delays, and leaks.",
                color: "border-purple-100 bg-purple-50/10 text-purple-700",
                icon: "M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
              },
              {
                title: "ESG Reporting",
                desc: "Compute real-time ESG metrics and aggregate data for regulatory BRSR frameworks.",
                color: "border-amber-100 bg-amber-50/10 text-amber-700",
                icon: "M9 17v-2m3 2v-4m3 4v-6m2 10H3a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
              },
              {
                title: "SustainAI Copilot",
                desc: "Query your process models using natural language powered by local Ollama AI models.",
                color: "border-teal-100 bg-teal-50/10 text-teal-700",
                icon: "M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z"
              }
            ].map((cap, i) => (
              <Card key={i} className={`p-5 border transition-all duration-300 hover:shadow-md hover:-translate-y-0.5 ${cap.color}`}>
                <div className="w-9 h-9 rounded-lg bg-white shadow-sm flex items-center justify-center mb-3">
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d={cap.icon} />
                  </svg>
                </div>
                <h3 className="font-bold text-slate-800 text-sm mb-1.5">{cap.title}</h3>
                <p className="text-slate-500 text-[11px] leading-relaxed">{cap.desc}</p>
              </Card>
            ))}
          </div>
        </section>

        {/* Workflow Timeline */}
        <section className="space-y-8">
          <div className="text-center space-y-2">
            <h2 className="text-2xl font-black text-slate-900 tracking-tight">System Workflow Timeline</h2>
            <p className="text-slate-500 text-xs max-w-md mx-auto">From raw event CSV ingestion to executive sustainability dashboards in minutes.</p>
          </div>

          <div className="relative">
            <div className="absolute top-1/2 left-4 right-4 h-0.5 bg-slate-200 -translate-y-1/2 z-0 hidden md:block" />
            <div className="grid grid-cols-1 md:grid-cols-5 gap-6 relative z-10">
              {[
                { step: "01", title: "CSV Upload", desc: "Drag and drop event log CSV files for automatic delimiter and scan checks." },
                { step: "02", title: "Schema Mapping", desc: "Map columns to Case ID, Activity, and Timestamps using AI heuristic suggestions." },
                { step: "03", title: "Discovery", desc: "Execute inductive and heuristics mining to construct process DFG nets." },
                { step: "04", title: "Attribute Carbon", desc: "Synthesize activity emissions metrics and isolate high-intensity hotspots." },
                { step: "05", title: "AI Copilot Response", desc: "Ask conversational queries and generate automated mitigation strategies." }
              ].map((flow, i) => (
                <div key={i} className="bg-white rounded-xl p-5 border border-slate-200/50 shadow-sm space-y-3 relative">
                  <div className="w-8 h-8 rounded-full bg-slate-100 text-slate-600 font-black text-xs flex items-center justify-center border border-slate-200">
                    {flow.step}
                  </div>
                  <h4 className="font-bold text-slate-800 text-sm">{flow.title}</h4>
                  <p className="text-slate-500 text-[11px] leading-relaxed">{flow.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Recent Analyses Section */}
        <section className="space-y-6">
          <div className="flex justify-between items-end">
            <div>
              <h2 className="text-2xl font-black text-slate-900 tracking-tight">Recent Process Analyses</h2>
              <p className="text-slate-500 text-xs mt-0.5">Quickly access completed process model discovery runs for your active workspace.</p>
            </div>
            {token && activeWorkspace && (
              <button 
                onClick={() => loadHistoryAndDatasets(activeWorkspace.id)} 
                className="text-xs font-bold text-emerald-600 hover:text-emerald-700 flex items-center gap-1.5"
              >
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 1121.21 7.89H18v3" />
                </svg>
                Refresh Log
              </button>
            )}
          </div>

          {!token ? (
            <Card className="p-10 text-center border border-slate-200 bg-white">
              <div className="w-12 h-12 bg-slate-100 rounded-full flex items-center justify-center text-slate-500 mx-auto mb-4 border border-slate-200">
                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                </svg>
              </div>
              <h3 className="font-bold text-slate-800 text-sm">Authentication Required</h3>
              <p className="text-slate-400 text-xs mt-1.5 max-w-sm mx-auto">Please sign in to view recent execution logs, manage carbon processes, and run interactive discovery analyses.</p>
              <div className="mt-5">
                <button 
                  onClick={() => router.push("/login")} 
                  className="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold rounded-lg transition-colors shadow-md"
                >
                  Sign In to Account
                </button>
              </div>
            </Card>
          ) : loadingHistory ? (
            <div className="py-20 text-center text-xs text-slate-500 font-semibold flex flex-col items-center gap-3">
              <div className="w-6 h-6 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin"></div>
              Loading recent execution history...
            </div>
          ) : localAnalyses.length === 0 ? (
            <Card className="p-10 text-center border border-slate-200 bg-white">
              <div className="w-12 h-12 bg-emerald-50 rounded-full flex items-center justify-center text-emerald-600 mx-auto mb-4 border border-emerald-100">
                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
                </svg>
              </div>
              <h3 className="font-bold text-slate-800 text-sm">No Discovery History Found</h3>
              <p className="text-slate-400 text-xs mt-1.5 max-w-sm mx-auto">No process discovery analysis runs are present in this workspace. Upload your first sustainability log to generate compliance insights.</p>
              <div className="mt-5">
                <button 
                  onClick={handleLaunchUpload} 
                  className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold rounded-lg transition-all shadow-md shadow-emerald-500/10"
                >
                  Upload First CSV Log
                </button>
              </div>
            </Card>
          ) : (
            <div className="bg-white border border-slate-200/60 rounded-xl overflow-hidden shadow-sm overflow-x-auto">
              <table className="w-full text-left border-collapse min-w-[700px]">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200/40 text-[10px] uppercase font-bold text-slate-500 tracking-wider">
                    <th className="px-6 py-4">Analysis Version</th>
                    <th className="px-6 py-4">Execution Date</th>
                    <th className="px-6 py-4">Status</th>
                    <th className="px-6 py-4">Dataset Name</th>
                    <th className="px-6 py-4 text-right">Quick Open</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-xs font-medium">
                  {localAnalyses.map((ana) => {
                    const dsName = datasetNames[ana.dataset_id] || "Loading dataset details...";
                    const isCompleted = ana.status === "completed" || ana.status === "ready";
                    const isFailed = ana.status === "failed";
                    
                    return (
                      <tr key={ana.id} className="hover:bg-slate-50/40 transition-colors">
                        <td className="px-6 py-4 font-bold text-slate-800">
                          Version {ana.analysis_version}
                        </td>
                        <td className="px-6 py-4 text-slate-500">
                          {formatHumanDate(ana.created_at)}
                        </td>
                        <td className="px-6 py-4">
                          <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold ${
                            isCompleted 
                              ? "bg-green-50 text-green-700 border border-green-100" 
                              : isFailed
                                ? "bg-red-50 text-red-700 border border-red-100"
                                : "bg-blue-50 text-blue-700 border border-blue-100 animate-pulse"
                          }`}>
                            {ana.status.toUpperCase()}
                          </span>
                        </td>
                        <td className="px-6 py-4 text-slate-600 max-w-[200px] truncate" title={dsName}>
                          {dsName}
                        </td>
                        <td className="px-6 py-4 text-right">
                          {isCompleted ? (
                            <button
                              onClick={() => handleQuickOpen(ana)}
                              className="px-3 py-1.5 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 rounded-lg text-xs font-bold transition-all border border-emerald-100/60"
                            >
                              Quick Open
                            </button>
                          ) : (
                            <span className="text-slate-400 text-xs italic">—</span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>

      </main>

      {/* Footer */}
      <footer className="bg-slate-900 border-t border-slate-800 px-6 py-8 text-center text-slate-500 text-xs">
        <p>© 2026 SustainOCPM. All rights reserved. Indo-Swiss Sustainability Framework Research.</p>
      </footer>

      {/* Guided Ingestion Overlay Wizard Modal */}
      {isUploadOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-sm p-4 overflow-y-auto">
          <UploadWizard 
            onClose={() => setIsUploadOpen(false)} 
            onSuccess={() => {
              setIsUploadOpen(false);
              if (activeWorkspace?.id) {
                loadHistoryAndDatasets(activeWorkspace.id);
              }
              // Redirect
              router.push("/dashboard");
            }}
          />
        </div>
      )}

    </div>
  );
}
