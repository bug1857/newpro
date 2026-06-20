"use client";

import React, { useState, useEffect, useCallback } from "react";
import { useCopilot } from "../../../context/CopilotContext";
import { Card } from "../../../components/Card";
import { Button } from "../../../components/Button";
import { api } from "../../../services/api";
import {
  ShieldAlert,
  AlertTriangle,
  RefreshCw,
  TrendingUp,
  Activity,
  Award,
  Calendar,
  Layers,
  Leaf,
  GitBranch,
  Play,
  Zap,
  Globe,
  Settings,
  HelpCircle
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  Cell
} from "recharts";

interface ProjectedOutputs {
  projected_process_fitness: number;
  projected_carbon_fitness: number;
  projected_sustainability_conformance: number;
  projected_esg_score: number;
  projected_emissions_kg: number;
  projected_budget_utilization: number;
  projected_violation_count: number;
  projected_risk_level: string;
}

interface ImpactAnalysis {
  emissions_saved_kg: number;
  emissions_saved_pct: number;
  esg_improvement: number;
  sustainability_conformance_change: number;
  fitness_change: number;
  risk_change: string;
}

interface ForecastExplanation {
  carbon_reduction_source: string;
  removed_violations: string[];
  fitness_change_reason: string;
  esg_change_reason: string;
}

interface DigitalTwinSnapshot {
  digital_twin_id?: string;
  scenario_name: string;
  baseline_version: number;
  digital_twin_version: number;
  digital_twin_run_id: string;
  confidence: number;
  confidence_band: string;
  simulation_status: string;
  forecast_explanation: ForecastExplanation;
  projected_outputs: ProjectedOutputs;
  impact_analysis: ImpactAnalysis;
  scenario_definition: Record<string, any>;
  snapshot_hash: string;
  snapshot_timestamp: string;
  source_reference_model_version: number;
  source_ocel_version: number;
  source_conformance_version: number;
  source_carbon_version: number;
  source_interaction_version: number;
  source_simulation_version: number;
  source_interoperability_version: number;
  source_carbon_fitness_version: number;
  source_sustainability_conformance_version: number;
}

interface BestStrategies {
  best_carbon_strategy: DigitalTwinSnapshot;
  best_esg_strategy: DigitalTwinSnapshot;
  best_balanced_strategy: DigitalTwinSnapshot;
}

export default function DigitalTwinPage() {
  const { selectedAnalysisId } = useCopilot();

  const [loading, setLoading] = useState(true);
  const [calculating, setCalculating] = useState(false);
  const [simulateError, setSimulateError] = useState<string | null>(null);
  const [data, setData] = useState<DigitalTwinSnapshot | null>(null);
  const [history, setHistory] = useState<DigitalTwinSnapshot[]>([]);
  const [best, setBest] = useState<BestStrategies | null>(null);

  // Scenario configuration form state
  const [action, setAction] = useState("replace_supplier");
  const [supplierId, setSupplierId] = useState("SUP-001");
  const [replacementSupplierId, setReplacementSupplierId] = useState("SUP-009");
  const [fromMode, setFromMode] = useState("Air");
  const [toMode, setToMode] = useState("Sea");
  const [reductionPct, setReductionPct] = useState(15);
  const [newBudgetKg, setNewBudgetKg] = useState(1000000);
  const [targetEsgScore, setTargetEsgScore] = useState(80);

  const fetchTwinData = useCallback(async () => {
    if (!selectedAnalysisId) return;
    try {
      setLoading(true);
      const res = await api.get(`/api/v1/digital-twin/${selectedAnalysisId}`);
      setData(res.data);

      const histRes = await api.get(`/api/v1/digital-twin/${selectedAnalysisId}/history`);
      setHistory(histRes.data);

      const bestRes = await api.get(`/api/v1/digital-twin/${selectedAnalysisId}/best`);
      setBest(bestRes.data);
    } catch (err: any) {
      if (err.response?.status !== 404 && err.response?.status !== 400) {
        console.warn("Failed to fetch digital twin data", err);
      }
      setData(null);
    } finally {
      setLoading(false);
    }
  }, [selectedAnalysisId]);

  useEffect(() => {
    fetchTwinData();
  }, [fetchTwinData]);

  const handleSimulate = async () => {
    if (!selectedAnalysisId) return;
    try {
      setCalculating(true);
      setSimulateError(null);
      const scenarioPayload: Record<string, any> = { action };
      if (action === "replace_supplier") {
        scenarioPayload.supplier_id = supplierId;
        scenarioPayload.replacement_supplier_id = replacementSupplierId;
      } else if (action === "replace_transport") {
        scenarioPayload.from_mode = fromMode;
        scenarioPayload.to_mode = toMode;
      } else if (action === "reduce_distance") {
        scenarioPayload.reduction_pct = Number(reductionPct);
      } else if (action === "increase_carbon_budget") {
        scenarioPayload.new_budget_kg = Number(newBudgetKg);
      } else if (action === "target_esg_score") {
        scenarioPayload.target_score = Number(targetEsgScore);
      }

      await api.post(`/api/v1/digital-twin/${selectedAnalysisId}/simulate`, scenarioPayload);
      await fetchTwinData();
    } catch (err: any) {
      const detail = err.response?.data?.detail || err.message || "Unknown error";
      setSimulateError(detail);
      console.warn("Failed to run scenario simulation", err);
    } finally {
      setCalculating(false);
    }
  };

  const handleVersionSelect = async (version: number) => {
    if (!selectedAnalysisId) return;
    try {
      setLoading(true);
      const res = await api.get(`/api/v1/digital-twin/${selectedAnalysisId}/version/${version}`);
      setData(res.data);
    } catch (err) {
      console.warn("Failed to fetch version", err);
    } finally {
      setLoading(false);
    }
  };

  if (!selectedAnalysisId) {
    return (
      <div className="flex-1 p-8 bg-gray-50 flex items-center justify-center min-h-screen">
        <div className="text-center p-8 max-w-md bg-white rounded-xl shadow-md border border-gray-100">
          <AlertTriangle className="h-16 w-16 text-yellow-500 mx-auto mb-4 animate-bounce" />
          <h2 className="text-2xl font-bold text-gray-800">No Analysis Selected</h2>
          <p className="text-gray-500 mt-2">Please select a process analysis in the sidebar or active panel to check the Digital Twin engine.</p>
        </div>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="flex-1 p-8 flex items-center justify-center min-h-screen bg-gray-50">
        <div className="text-center">
          <RefreshCw className="h-12 w-12 animate-spin text-emerald-500 mx-auto mb-4" />
          <p className="text-gray-600 font-semibold">Configuring Sustainability Digital Twin State...</p>
        </div>
      </div>
    );
  }

  const maxEmissions = data ? data.projected_outputs.projected_emissions_kg + data.impact_analysis.emissions_saved_kg : 0;
  const divisor = maxEmissions > 5000 ? 1000.0 : 1.0;
  const emissionsName = divisor === 1000.0 ? "Emissions (x1000 kg)" : "Emissions (kg)";

  // Pre-process current vs predicted chart data
  const chartData = data ? [
    {
      name: emissionsName,
      Baseline: roundVal(maxEmissions) / divisor,
      Projected: roundVal(data.projected_outputs.projected_emissions_kg) / divisor
    },
    {
      name: "ESG Score",
      Baseline: roundVal(data.projected_outputs.projected_esg_score - data.impact_analysis.esg_improvement),
      Projected: roundVal(data.projected_outputs.projected_esg_score)
    },
    {
      name: "Sustainability Conformance",
      Baseline: roundVal((data.projected_outputs.projected_sustainability_conformance - data.impact_analysis.sustainability_conformance_change) * 100),
      Projected: roundVal(data.projected_outputs.projected_sustainability_conformance * 100)
    },
    {
      name: "Process Fitness",
      Baseline: roundVal((data.projected_outputs.projected_process_fitness - data.impact_analysis.fitness_change) * 100),
      Projected: roundVal(data.projected_outputs.projected_process_fitness * 100)
    }
  ] : [];

  function roundVal(n: number): number {
    return Math.round((n + Number.EPSILON) * 100) / 100;
  }

  return (
    <div className="flex-1 p-8 bg-gray-50 overflow-y-auto min-h-screen">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-8">
        <div>
          <h1 className="text-3xl font-black text-gray-900 flex items-center gap-2 tracking-tight">
            <Globe className="h-8 w-8 text-emerald-600 animate-spin" style={{ animationDuration: "12s" }} />
            Sustainability Digital Twin
          </h1>
          <p className="text-gray-500 mt-1 font-medium">Forward-Looking Risk Forecaster & Decarbonization Sandbox</p>
        </div>
        <div className="flex items-center gap-3">
          {history.length > 0 && (
            <select
              className="border border-gray-200 rounded-lg px-4 py-2.5 text-sm bg-white font-semibold text-gray-700 shadow-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
              onChange={(e) => handleVersionSelect(Number(e.target.value))}
              value={data?.digital_twin_version || ""}
            >
              {history.map((h) => (
                <option key={h.digital_twin_version} value={h.digital_twin_version}>
                  Version {h.digital_twin_version} - {h.scenario_name}
                </option>
              ))}
            </select>
          )}
          <Button
            onClick={fetchTwinData}
            className="flex items-center gap-2 bg-white border border-gray-200 text-gray-700 hover:bg-gray-50 px-4 py-2.5 rounded-lg shadow-sm font-semibold transition-all"
          >
            <RefreshCw className="h-4 w-4" />
            Sync Twin State
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Panel: Scenario Builder */}
        <div className="lg:col-span-1 space-y-8">
          <Card className="p-6 bg-white border border-gray-100 shadow-sm">
            <h3 className="text-lg font-bold text-gray-800 mb-6 flex items-center gap-2 border-b border-gray-150 pb-3">
              <Settings className="h-5 w-5 text-emerald-500" />
              Scenario Configurator
            </h3>
            
            <div className="space-y-5">
              <div>
                <label className="block text-xs font-black text-gray-400 uppercase tracking-wider mb-2">Simulated Decision Action</label>
                <select
                  value={action}
                  onChange={(e) => setAction(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm text-gray-800 bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500"
                >
                  <option value="replace_supplier">Supplier Replacement</option>
                  <option value="replace_transport">Transport Mode Shift</option>
                  <option value="reduce_distance">Local Sourcing / Distance Reduction</option>
                  <option value="increase_carbon_budget">Carbon Budget Target Adjustment</option>
                  <option value="target_esg_score">ESG Target Planning</option>
                </select>
              </div>

              {action === "replace_supplier" && (
                <div className="space-y-4 pt-2">
                  <div>
                    <label className="block text-xs font-bold text-gray-500 mb-1">Target Supplier</label>
                    <input
                      type="text"
                      value={supplierId}
                      onChange={(e) => setSupplierId(e.target.value)}
                      className="w-full px-3 py-2 border border-gray-250 rounded-lg text-sm text-gray-800 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                      placeholder="e.g. SUP-001"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold text-gray-500 mb-1">Replacement Supplier</label>
                    <input
                      type="text"
                      value={replacementSupplierId}
                      onChange={(e) => setReplacementSupplierId(e.target.value)}
                      className="w-full px-3 py-2 border border-gray-250 rounded-lg text-sm text-gray-800 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                      placeholder="e.g. SUP-009"
                    />
                  </div>
                </div>
              )}

              {action === "replace_transport" && (
                <div className="space-y-4 pt-2">
                  <div>
                    <label className="block text-xs font-bold text-gray-500 mb-1">From Transport Mode</label>
                    <select
                      value={fromMode}
                      onChange={(e) => setFromMode(e.target.value)}
                      className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm text-gray-800 bg-white"
                    >
                      <option value="Air">Air Freight</option>
                      <option value="Road">Road Freight</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-bold text-gray-500 mb-1">To Transport Mode</label>
                    <select
                      value={toMode}
                      onChange={(e) => setToMode(e.target.value)}
                      className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm text-gray-800 bg-white"
                    >
                      <option value="Sea">Sea Freight</option>
                      <option value="Rail">Rail Freight</option>
                    </select>
                  </div>
                </div>
              )}

              {action === "reduce_distance" && (
                <div className="space-y-4 pt-2">
                  <div>
                    <label className="block text-xs font-bold text-gray-500 mb-1">Reduction Percentage (%)</label>
                    <input
                      type="number"
                      value={reductionPct}
                      onChange={(e) => setReductionPct(Number(e.target.value))}
                      className="w-full px-3 py-2 border border-gray-250 rounded-lg text-sm text-gray-800 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                      min="1"
                      max="100"
                    />
                  </div>
                </div>
              )}

              {action === "increase_carbon_budget" && (
                <div className="space-y-4 pt-2">
                  <div>
                    <label className="block text-xs font-bold text-gray-500 mb-1">New Carbon Budget (kg CO2e)</label>
                    <input
                      type="number"
                      value={newBudgetKg}
                      onChange={(e) => setNewBudgetKg(Number(e.target.value))}
                      className="w-full px-3 py-2 border border-gray-250 rounded-lg text-sm text-gray-800 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                    />
                  </div>
                </div>
              )}

              {action === "target_esg_score" && (
                <div className="space-y-4 pt-2">
                  <div>
                    <label className="block text-xs font-bold text-gray-500 mb-1">Target ESG Score (0-100)</label>
                    <input
                      type="number"
                      value={targetEsgScore}
                      onChange={(e) => setTargetEsgScore(Number(e.target.value))}
                      className="w-full px-3 py-2 border border-gray-250 rounded-lg text-sm text-gray-800 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                      min="1"
                      max="100"
                    />
                  </div>
                </div>
              )}

              <Button
                onClick={handleSimulate}
                disabled={calculating}
                className="w-full flex items-center justify-center gap-2 bg-emerald-600 hover:bg-emerald-700 text-foreground py-3 rounded-lg shadow-md font-semibold mt-4 transition-all"
              >
                <Play className="h-4 w-4 fill-white" />
                {calculating ? "Simulating..." : "Run Projected Simulation"}
              </Button>

              {simulateError && (
                <div className="mt-3 p-3 bg-amber-50 border border-amber-300 rounded-lg text-xs">
                  <p className="font-bold text-amber-800 mb-1">Simulation Failed</p>
                  <p className="text-amber-700 leading-relaxed">{simulateError}</p>
                </div>
              )}
            </div>
          </Card>

          {/* Active Explanation Panel */}
          {data && (
            <Card className="p-6 bg-gradient-to-br from-emerald-900 to-slate-900 text-foreground shadow-md">
              <h3 className="text-md font-black tracking-tight uppercase text-emerald-400 mb-4 flex items-center gap-2">
                <Zap className="h-4 w-4" />
                Scenario Projected Impact Summary
              </h3>
              <div className="space-y-4 text-xs font-medium">
                <div>
                  <div className="text-text-muted font-bold uppercase text-[9px] mb-1">Simulation Status</div>
                  <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold ${
                    data.simulation_status === "completed" ? "bg-emerald-500/20 text-emerald-300" : "bg-yellow-500/20 text-yellow-300"
                  }`}>
                    {data.simulation_status.toUpperCase()}
                  </span>
                </div>
                <div>
                  <div className="text-text-muted font-bold uppercase text-[9px] mb-1">Carbon Reduction Source</div>
                  <div className="text-foreground font-bold font-mono">{data.forecast_explanation.carbon_reduction_source.toUpperCase()}</div>
                </div>
                <div>
                  <div className="text-text-muted font-bold uppercase text-[9px] mb-1">Removed Violations</div>
                  <div className="flex flex-wrap gap-1 mt-1">
                    {data.forecast_explanation.removed_violations.map((v) => (
                      <span key={v} className="bg-slate-100 px-2 py-0.5 rounded border border-border-color text-[10px] font-semibold text-foreground">
                        {v}
                      </span>
                    ))}
                    {data.forecast_explanation.removed_violations.length === 0 && (
                      <span className="text-text-muted font-bold italic">No violations removed</span>
                    )}
                  </div>
                </div>
                <div>
                  <div className="text-text-muted font-bold uppercase text-[9px] mb-1">Conformance Score Reasoning</div>
                  <p className="text-foreground mt-0.5">{data.forecast_explanation.fitness_change_reason}</p>
                </div>
                <div>
                  <div className="text-text-muted font-bold uppercase text-[9px] mb-1">ESG Score Reasoning</div>
                  <p className="text-foreground mt-0.5">{data.forecast_explanation.esg_change_reason}</p>
                </div>
              </div>
            </Card>
          )}
        </div>

        {/* Right Panel: Simulation Output */}
        <div className="lg:col-span-2 space-y-8">
          {!data ? (
            <Card className="p-16 text-center border-dashed border-2 border-gray-300 bg-white">
              <Globe className="h-16 w-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-xl font-bold text-gray-900">No Digital Twin Simulation Run</h3>
              <p className="text-gray-500 mt-2 max-w-sm mx-auto">
                Configure a decision action on the left configurator panel to generate projected conformance and carbon fitness impacts.
              </p>
            </Card>
          ) : (
            <>
              {/* Twin KPI Grid */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
                <Card className="p-5 bg-white border border-gray-100 shadow-sm relative overflow-hidden group hover:shadow-md transition-all">
                  <div className="absolute top-0 right-0 p-2 text-emerald-500 bg-emerald-50 rounded-bl-xl">
                    <Leaf className="h-4 w-4" />
                  </div>
                  <h4 className="text-xs font-black text-gray-400 uppercase tracking-wider mb-1">Emissions Saved</h4>
                  <p className="text-2xl font-black text-emerald-600">{data.impact_analysis.emissions_saved_kg.toLocaleString()} kg</p>
                  <div className="text-xs text-gray-500 mt-2 font-medium">-{data.impact_analysis.emissions_saved_pct}% from baseline</div>
                </Card>

                <Card className="p-5 bg-white border border-gray-100 shadow-sm relative overflow-hidden group hover:shadow-md transition-all">
                  <div className="absolute top-0 right-0 p-2 text-blue-500 bg-blue-50 rounded-bl-xl">
                    <Award className="h-4 w-4" />
                  </div>
                  <h4 className="text-xs font-black text-gray-400 uppercase tracking-wider mb-1">ESG Improvement</h4>
                  <p className={`text-2xl font-black ${data.impact_analysis.esg_improvement >= 0 ? "text-emerald-600" : "text-red-600"}`}>
                    {data.impact_analysis.esg_improvement >= 0 ? "+" : ""}{data.impact_analysis.esg_improvement} pts
                  </p>
                  <div className="text-xs text-gray-500 mt-2 font-medium">Projected: {data.projected_outputs.projected_esg_score}</div>
                </Card>

                <Card className="p-5 bg-white border border-gray-100 shadow-sm relative overflow-hidden group hover:shadow-md transition-all">
                  <div className="absolute top-0 right-0 p-2 text-purple-500 bg-purple-50 rounded-bl-xl">
                    <TrendingUp className="h-4 w-4" />
                  </div>
                  <h4 className="text-xs font-black text-gray-400 uppercase tracking-wider mb-1">Conformance Change</h4>
                  <p className={`text-2xl font-black ${data.impact_analysis.sustainability_conformance_change >= 0 ? "text-emerald-600" : "text-red-600"}`}>
                    {data.impact_analysis.sustainability_conformance_change >= 0 ? "+" : ""}{(data.impact_analysis.sustainability_conformance_change * 100).toFixed(0)}%
                  </p>
                  <div className="text-xs text-gray-500 mt-2 font-medium">Projected: {(data.projected_outputs.projected_sustainability_conformance * 100).toFixed(0)}%</div>
                </Card>

                <Card className="p-5 bg-white border border-gray-100 shadow-sm relative overflow-hidden group hover:shadow-md transition-all">
                  <div className="absolute top-0 right-0 p-2 text-indigo-500 bg-indigo-50 rounded-bl-xl">
                    <GitBranch className="h-4 w-4" />
                  </div>
                  <h4 className="text-xs font-black text-gray-400 uppercase tracking-wider mb-1">Simulation Confidence</h4>
                  <p className="text-2xl font-black text-indigo-600">{data.confidence}%</p>
                  <div className="text-xs mt-2 font-black">
                    <span className={`px-2 py-0.5 rounded text-[10px] ${
                      data.confidence_band === "HIGH" ? "bg-emerald-100 text-emerald-800" : data.confidence_band === "MEDIUM" ? "bg-yellow-100 text-yellow-800" : "bg-red-100 text-red-800"
                    }`}>
                      {data.confidence_band} CONFIDENCE
                    </span>
                  </div>
                </Card>
              </div>

              {/* Current vs Projected State Chart */}
              <Card className="p-6 bg-white border border-gray-100 shadow-sm">
                <h3 className="text-lg font-bold text-gray-800 mb-6 flex items-center gap-2">
                  <TrendingUp className="h-5 w-5 text-emerald-600" />
                  Digital Twin Forecast (Baseline vs Projected State)
                </h3>
                <div className="h-80">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E5E7EB" />
                      <XAxis dataKey="name" stroke="#9CA3AF" />
                      <YAxis stroke="#9CA3AF" />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="Baseline" fill="#94A3B8" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="Projected" fill="#10B981" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              {/* Optimization Strategies Panel */}
              {best && (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  <Card className="p-5 bg-gradient-to-br from-emerald-600 to-teal-700 text-foreground shadow-md relative overflow-hidden border-none hover:shadow-lg transition-all">
                    <div className="absolute top-0 right-0 p-2 text-foreground/20">
                      <Leaf className="h-8 w-8" />
                    </div>
                    <div className="text-xxs uppercase tracking-widest font-black text-emerald-200">Optimal strategy</div>
                    <h4 className="text-lg font-black mt-1">Best Carbon Strategy</h4>
                    <p className="text-xs text-emerald-100 mt-2 font-medium italic">
                      Action: {best.best_carbon_strategy.scenario_name.toUpperCase()}
                    </p>
                    <div className="text-sm font-black mt-4">
                      -{best.best_carbon_strategy.impact_analysis.emissions_saved_kg.toLocaleString()} kg CO2e
                    </div>
                    <div className="text-[10px] text-emerald-200 mt-1 font-semibold">Maximum decarbonization pathway</div>
                  </Card>

                  <Card className="p-5 bg-gradient-to-br from-blue-600 to-indigo-700 text-foreground shadow-md relative overflow-hidden border-none hover:shadow-lg transition-all">
                    <div className="absolute top-0 right-0 p-2 text-foreground/20">
                      <Award className="h-8 w-8" />
                    </div>
                    <div className="text-xxs uppercase tracking-widest font-black text-blue-200">Optimal strategy</div>
                    <h4 className="text-lg font-black mt-1">Best ESG Strategy</h4>
                    <p className="text-xs text-blue-100 mt-2 font-medium italic">
                      Action: {best.best_esg_strategy.scenario_name.toUpperCase()}
                    </p>
                    <div className="text-sm font-black mt-4">
                      +{best.best_esg_strategy.impact_analysis.esg_improvement} ESG Score points
                    </div>
                    <div className="text-[10px] text-blue-200 mt-1 font-semibold">Maximum compliance compliance</div>
                  </Card>

                  <Card className="p-5 bg-gradient-to-br from-purple-600 to-indigo-600 text-foreground shadow-md relative overflow-hidden border-none hover:shadow-lg transition-all">
                    <div className="absolute top-0 right-0 p-2 text-foreground/20">
                      <Zap className="h-8 w-8" />
                    </div>
                    <div className="text-xxs uppercase tracking-widest font-black text-purple-200">Optimal strategy</div>
                    <h4 className="text-lg font-black mt-1">Best Balanced Strategy</h4>
                    <p className="text-xs text-purple-100 mt-2 font-medium italic">
                      Action: {best.best_balanced_strategy.scenario_name.toUpperCase()}
                    </p>
                    <div className="text-sm font-black mt-4">
                      +{(best.best_balanced_strategy.impact_analysis.sustainability_conformance_change * 100).toFixed(0)}% Conformance
                    </div>
                    <div className="text-[10px] text-purple-200 mt-1 font-semibold">Maximum trade-off performance</div>
                  </Card>
                </div>
              )}

              {/* Lineage Traceability Drawer */}
              <Card className="p-6 bg-card-bg text-foreground border-none shadow-lg relative overflow-hidden">
                <div className="absolute top-0 right-0 bg-emerald-600/10 px-4 py-2 text-xxs font-mono text-emerald-400 rounded-bl-xl select-none uppercase tracking-widest font-black">
                  Digital Twin Lineage Active
                </div>
                <h3 className="text-lg font-black tracking-tight mb-6 flex items-center gap-2 text-foreground">
                  <GitBranch className="h-5 w-5 text-emerald-400 animate-pulse" />
                  Sustainability digital twin Lineage trace
                </h3>
                
                <div className="grid grid-cols-3 sm:grid-cols-5 lg:grid-cols-9 gap-3 mb-6 text-center">
                  <div className="p-2.5 bg-slate-100 rounded-lg border border-border-color">
                    <div className="text-[9px] uppercase font-bold text-text-muted">Ref Model</div>
                    <div className="text-md font-black text-foreground mt-0.5">v{data.source_reference_model_version}</div>
                  </div>
                  <div className="p-2.5 bg-slate-100 rounded-lg border border-border-color">
                    <div className="text-[9px] uppercase font-bold text-text-muted">OCEL</div>
                    <div className="text-md font-black text-foreground mt-0.5">v{data.source_ocel_version}</div>
                  </div>
                  <div className="p-2.5 bg-slate-100 rounded-lg border border-border-color">
                    <div className="text-[9px] uppercase font-bold text-text-muted">Conformance</div>
                    <div className="text-md font-black text-foreground mt-0.5">v{data.source_conformance_version}</div>
                  </div>
                  <div className="p-2.5 bg-slate-100 rounded-lg border border-border-color">
                    <div className="text-[9px] uppercase font-bold text-text-muted">Carbon</div>
                    <div className="text-md font-black text-foreground mt-0.5">v{data.source_carbon_version}</div>
                  </div>
                  <div className="p-2.5 bg-slate-100 rounded-lg border border-border-color">
                    <div className="text-[9px] uppercase font-bold text-text-muted">Interaction</div>
                    <div className="text-md font-black text-foreground mt-0.5">v{data.source_interaction_version}</div>
                  </div>
                  <div className="p-2.5 bg-slate-100 rounded-lg border border-border-color">
                    <div className="text-[9px] uppercase font-bold text-text-muted">Sim</div>
                    <div className="text-md font-black text-foreground mt-0.5">v{data.source_simulation_version}</div>
                  </div>
                  <div className="p-2.5 bg-slate-100 rounded-lg border border-border-color">
                    <div className="text-[9px] uppercase font-bold text-text-muted">Interop</div>
                    <div className="text-md font-black text-foreground mt-0.5">v{data.source_interoperability_version}</div>
                  </div>
                  <div className="p-2.5 bg-slate-100 rounded-lg border border-border-color">
                    <div className="text-[9px] uppercase font-bold text-text-muted">Carbon Fit</div>
                    <div className="text-md font-black text-foreground mt-0.5">v{data.source_carbon_fitness_version}</div>
                  </div>
                  <div className="p-2.5 bg-slate-100 rounded-lg border border-border-color bg-emerald-950/20 border-emerald-800/50">
                    <div className="text-[9px] uppercase font-bold text-emerald-400">Sustain Conformance</div>
                    <div className="text-md font-black text-foreground mt-0.5">v{data.source_sustainability_conformance_version}</div>
                  </div>
                </div>

                <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-4 bg-slate-950 rounded-xl border border-border-color text-xs font-mono">
                  <div className="flex-1 min-w-0">
                    <div className="text-text-muted uppercase font-black tracking-wider text-[9px] mb-1">Cryptographic Snapshot Signature</div>
                    <div className="text-emerald-400 truncate font-semibold">{data.snapshot_hash}</div>
                  </div>
                  <div className="text-left sm:text-right shrink-0">
                    <div className="text-text-muted uppercase font-black tracking-wider text-[9px] mb-1">Simulation Timestamp</div>
                    <div className="text-foreground">{new Date(data.snapshot_timestamp).toUTCString()}</div>
                  </div>
                </div>
              </Card>

              {/* Version History Table */}
              <Card className="p-6 bg-white border border-gray-100 shadow-sm">
                <h3 className="text-lg font-bold text-gray-800 mb-6 flex items-center gap-2">
                  <Calendar className="h-5 w-5 text-gray-500" />
                  Digital Twin Scenario History
                </h3>
                <div className="relative border-l border-gray-200 ml-4 pl-6 space-y-8">
                  {history.map((h, i) => (
                    <div key={h.digital_twin_version} className="relative">
                      <div className="absolute -left-[31px] top-1.5 bg-white border-2 border-emerald-500 rounded-full h-4 w-4"></div>
                      <div className="flex flex-col md:flex-row md:items-center justify-between gap-2">
                        <div>
                          <h4 className="text-sm font-bold text-gray-900 flex items-center gap-2">
                            Version {h.digital_twin_version} - {h.scenario_name.toUpperCase()}
                            {i === 0 && (
                              <span className="inline-flex items-center px-2 py-0.5 rounded text-xxs font-bold bg-emerald-100 text-emerald-800">
                                Active
                              </span>
                            )}
                          </h4>
                          <p className="text-xs text-gray-500 font-mono mt-1">Hash: {h.snapshot_hash}</p>
                        </div>
                        <div className="text-right">
                          <div className="text-xs text-gray-500 font-semibold">
                            Baseline Conformance: v{h.baseline_version} | Timestamp: {new Date(h.snapshot_timestamp).toLocaleString()}
                          </div>
                          <div className="text-sm text-emerald-600 font-bold mt-1">
                            Emissions Saved: {h.impact_analysis.emissions_saved_kg.toLocaleString()} kg (-{h.impact_analysis.emissions_saved_pct}%)
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
