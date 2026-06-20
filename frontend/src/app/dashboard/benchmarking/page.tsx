"use client";
import React, { useState } from "react";
import { Card } from "../../../components/Card";
import { useCopilot } from "../../../context/CopilotContext";
import { useAuth } from "../../../context/AuthContext";
import { api } from "../../../services/api";
import {
  Play,
  Download,
  BarChart2,
  CheckCircle,
  AlertTriangle,
  Clock,
  Zap
} from "lucide-react";

interface BenchmarkResult {
  model: string;
  provider: string;
  latency_ms: number;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  model_memory_gb: number;
  hallucination_risk: string;
  hallucination_risk_score: number; // 0-100
  contract_compliance_score: number; // 0-100
  response_text: string;
}

export default function BenchmarkingPage() {
  const { selectedAnalysisId } = useCopilot();
  const { activeWorkspace } = useAuth();
  
  const [running, setRunning] = useState(false);
  const [results, setResults] = useState<BenchmarkResult[]>([]);
  const [testQuery, setTestQuery] = useState("Explain the root cause of high carbon emissions in the current supplier routes and recommend optimizations.");

  const handleRunBenchmark = async () => {
    if (!activeWorkspace) return;
    setRunning(true);
    setResults([]);
    try {
      const res = await api.post("/api/v1/benchmarking/run", {
        prompt: testQuery,
        workspace_id: activeWorkspace.id,
        analysis_id: selectedAnalysisId || undefined
      });
      setResults(res.data);
    } catch (err: any) {
      console.error("Failed to run benchmark", err);
    } finally {
      setRunning(false);
    }
  };

  const exportJSON = () => {
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(results, null, 2));
    const dlAnchorElem = document.createElement('a');
    dlAnchorElem.setAttribute("href", dataStr);
    dlAnchorElem.setAttribute("download", "benchmark_results.json");
    dlAnchorElem.click();
  };

  if (!activeWorkspace) {
    return (
      <div className="flex-1 p-8 bg-gray-50 flex items-center justify-center min-h-screen">
        <div className="text-center p-8 max-w-md bg-white rounded-xl shadow-md border border-gray-100">
          <AlertTriangle className="h-16 w-16 text-yellow-500 mx-auto mb-4 animate-bounce" />
          <h2 className="text-2xl font-bold text-gray-800">No Workspace Selected</h2>
          <p className="text-gray-500 mt-2">Please select a workspace in the sidebar or active panel.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="w-full space-y-6 pb-12 text-foreground">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border-color pb-5">
        <div>
          <h1 className="text-xl font-bold text-foreground tracking-tight">AI Benchmarking</h1>
          <p className="text-xs text-text-muted mt-1">
            Compare model performance, latency, memory footprint, hallucination risk, and response contract compliance.
          </p>
        </div>
        <button
          onClick={exportJSON}
          disabled={results.length === 0}
          className="bg-slate-100 hover:bg-slate-700 border border-border-color text-foreground text-xs font-semibold py-2 px-4 rounded flex items-center gap-2 transition-all cursor-pointer disabled:opacity-50"
        >
          <Download className="h-4 w-4" />
          Export benchmark_results.json
        </button>
      </div>

      <Card className="p-5 bg-slate-100 border-border-color">
        <div className="flex flex-col md:flex-row gap-4 items-end">
          <div className="flex-1 w-full">
            <label className="block text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2">
              Live Test Prompt
            </label>
            <input
              type="text"
              value={testQuery}
              onChange={(e) => setTestQuery(e.target.value)}
              disabled={running}
              className="w-full px-3 py-2 bg-background border border-border-color rounded text-sm text-foreground focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 outline-none"
            />
          </div>
          <button
            onClick={handleRunBenchmark}
            disabled={running}
            className="bg-indigo-600 hover:bg-indigo-500 text-foreground text-xs font-semibold py-2.5 px-6 rounded flex items-center gap-2 transition-all disabled:opacity-50 whitespace-nowrap h-[38px]"
          >
            {running ? <Zap className="h-4 w-4 animate-pulse" /> : <Play className="h-4 w-4" />}
            {running ? "Running Benchmarks..." : "Run Across All Models"}
          </button>
        </div>
      </Card>

      {/* Benchmark Table */}
      <Card className="bg-slate-100 border-border-color overflow-hidden">
        <div className="p-4 border-b border-border-color bg-slate-50 flex items-center gap-2">
          <BarChart2 className="h-4 w-4 text-indigo-500" />
          <h2 className="text-xs font-bold text-foreground uppercase tracking-wider">Performance Metrics</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-background text-text-muted uppercase">
              <tr>
                <th className="px-4 py-3 font-medium border-b border-border-color">Model</th>
                <th className="px-4 py-3 font-medium border-b border-border-color">Latency</th>
                <th className="px-4 py-3 font-medium border-b border-border-color">Prompt / Comp / Total Tokens</th>
                <th className="px-4 py-3 font-medium border-b border-border-color">Memory Footprint</th>
                <th className="px-4 py-3 font-medium border-b border-border-color">Hallucination Risk</th>
                <th className="px-4 py-3 font-medium border-b border-border-color">Contract Compliance</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-700 text-foreground">
              {results.length === 0 && !running && (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-text-muted">
                    No benchmarks run. Click the button above to start.
                  </td>
                </tr>
              )}
              {results.map((res, i) => (
                <tr key={i} className="hover:bg-slate-700/30">
                  <td className="px-4 py-3 font-bold text-foreground">{res.model}</td>
                  <td className="px-4 py-3 font-mono text-foreground">{res.latency_ms} ms</td>
                  <td className="px-4 py-3 font-mono text-foreground">
                    {res.prompt_tokens} / {res.completion_tokens} / {res.total_tokens}
                  </td>
                  <td className="px-4 py-3 font-mono text-foreground">{res.model_memory_gb.toFixed(1)} GB</td>
                  <td className="px-4 py-3">
                    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                      res.hallucination_risk === 'Low' ? 'bg-emerald-50 text-emerald-700 border border-emerald-250/30' : 
                      'bg-yellow-950/40 text-yellow-400 border border-yellow-900/30'
                    }`}>
                      {res.hallucination_risk === 'Low' ? <CheckCircle className="h-3 w-3" /> : <AlertTriangle className="h-3 w-3" />}
                      {res.hallucination_risk} ({res.hallucination_risk_score}%)
                    </span>
                  </td>
                  <td className="px-4 py-3 font-bold">
                    <div className="flex items-center gap-2">
                      <div className="w-16 h-1.5 bg-slate-700 rounded overflow-hidden">
                        <div 
                          className="h-full bg-indigo-500" 
                          style={{ width: `${res.contract_compliance_score}%` }} 
                        />
                      </div>
                      <span>{res.contract_compliance_score}%</span>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Side-by-side Outputs */}
      {results.length > 0 && (
        <div className="space-y-4">
          <h2 className="text-xs font-bold text-foreground uppercase tracking-wider pl-1">Side-by-Side Outputs</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {results.map((res, i) => (
              <Card key={i} className="bg-slate-100 border-border-color overflow-hidden flex flex-col">
                <div className="p-3 border-b border-border-color bg-slate-50 flex justify-between items-center">
                  <span className="text-xs font-bold text-foreground truncate" title={res.model}>{res.model}</span>
                  <span className="text-[9px] text-text-muted font-mono flex items-center gap-1"><Clock className="h-3 w-3"/> {res.latency_ms}ms</span>
                </div>
                <div className="p-4 text-xs text-foreground whitespace-pre-wrap flex-1 overflow-y-auto max-h-[300px] custom-scrollbar leading-relaxed">
                  {res.response_text}
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
