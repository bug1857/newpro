"use client";

import React, { useState, useEffect, useMemo } from "react";
import { useAuth } from "../../context/AuthContext";
import { useCopilot } from "../../context/CopilotContext";
import { api } from "../../services/api";
import { RefreshCw, AlertCircle, Sparkles } from "lucide-react";

// Executive Cockpit components
import { KPIStrip } from "./components/executive/KPIStrip";
import { RiskTable } from "./components/executive/RiskTable";
import { CarbonHotspots } from "./components/executive/CarbonHotspots";
import { TwinRecommendations } from "./components/executive/TwinRecommendations";
import { ExecutiveSummary } from "./components/executive/ExecutiveSummary";

export default function ConsolidatedDashboard() {
  const {
    activeOrg,
    activeWorkspace,
    organizations,
    workspaces,
    projects,
    selectOrg,
    selectWorkspace,
    token
  } = useAuth();

  const {
    selectedProjectId,
    selectedAnalysisId,
    analyses,
    loadingAnalyses,
    setSelectedProjectId,
    setSelectedAnalysisId,
    health
  } = useCopilot();

  // Local state for Sprint 6 data sources
  const [conformanceData, setConformanceData] = useState<any>(null);
  const [loadingConformance, setLoadingConformance] = useState(false);

  const [carbonFitnessData, setCarbonFitnessData] = useState<any>(null);
  const [loadingCarbonFitness, setLoadingCarbonFitness] = useState(false);

  const [twinBestData, setTwinBestData] = useState<any>(null);
  const [loadingTwin, setLoadingTwin] = useState(false);

  const [esgScores, setEsgScores] = useState<any[]>([]);
  const [loadingEsg, setLoadingEsg] = useState(false);

  // Set document title
  useEffect(() => {
    document.title = "SustainOCPM Dashboard - Executive Command Center";
  }, []);

  // Fetch all Executive Command Center data when context changes
  useEffect(() => {
    if (selectedAnalysisId && token) {
      fetchExecutiveData(selectedAnalysisId);
    } else {
      setConformanceData(null);
      setCarbonFitnessData(null);
      setTwinBestData(null);
    }
  }, [selectedAnalysisId, token]);

  // Fetch ESG scores when workspace changes
  useEffect(() => {
    if (activeWorkspace?.id && token) {
      fetchEsgScores(activeWorkspace.id);
    } else {
      setEsgScores([]);
    }
  }, [activeWorkspace, token]);

  const fetchEsgScores = async (wsId: string) => {
    setLoadingEsg(true);
    try {
      const res = await api.get(`/api/v1/esg/scores?workspace_id=${wsId}`);
      const list = Array.isArray(res.data) ? res.data : (res.data?.data || []);
      setEsgScores(list);
    } catch (err) {
      console.warn("Failed fetching ESG scores", err);
      setEsgScores([]);
    } finally {
      setLoadingEsg(false);
    }
  };

  const fetchExecutiveData = async (analysisId: string) => {
    // 1. Fetch Sustainability Conformance Snapshot
    setLoadingConformance(true);
    try {
      const res = await api.get(`/api/v1/sustainability-conformance/${analysisId}`);
      setConformanceData(res.data || null);
    } catch (err) {
      console.warn("Failed fetching sustainability conformance snapshot", err);
      setConformanceData(null);
    } finally {
      setLoadingConformance(false);
    }

    // 2. Fetch Carbon Fitness Snapshot (which includes the enhanced hotspots)
    setLoadingCarbonFitness(true);
    try {
      const res = await api.get(`/api/v1/carbon-fitness/${analysisId}`);
      setCarbonFitnessData(res.data || null);
    } catch (err) {
      console.warn("Failed fetching carbon fitness snapshot", err);
      setCarbonFitnessData(null);
    } finally {
      setLoadingCarbonFitness(false);
    }

    // 3. Fetch Digital Twin best strategies
    setLoadingTwin(true);
    try {
      const res = await api.get(`/api/v1/digital-twin/${analysisId}/best`);
      setTwinBestData(res.data || null);
    } catch (err) {
      console.warn("Failed fetching digital twin best strategies", err);
      setTwinBestData(null);
    } finally {
      setLoadingTwin(false);
    }
  };

  const handleRefreshAll = () => {
    if (selectedAnalysisId) fetchExecutiveData(selectedAnalysisId);
    if (activeWorkspace?.id) fetchEsgScores(activeWorkspace.id);
  };

  // Metric Mappings
  const esgScoreVal = conformanceData?.esg_compliance_score !== undefined
    ? conformanceData.esg_compliance_score / 100
    : null;

  const sustainabilityConformanceVal = conformanceData?.sustainability_conformance !== undefined
    ? conformanceData.sustainability_conformance
    : null;

  const carbonFitnessVal = conformanceData?.carbon_fitness !== undefined
    ? conformanceData.carbon_fitness
    : null;

  const processFitnessVal = conformanceData?.process_fitness !== undefined
    ? conformanceData.process_fitness
    : null;

  const budgetUtilizationVal = carbonFitnessData?.budget_utilization_pct !== undefined
    ? carbonFitnessData.budget_utilization_pct
    : null;

  return (
    <div className="space-y-8 w-full pb-16 bg-[#111827] min-h-screen text-[#f8fafc] px-6 py-8">
      
      {/* -----------------------------------------------------------------------
          HEADER & CONTEXT SELECTORS
          ----------------------------------------------------------------------- */}
      <header className="flex flex-col lg:flex-row justify-between items-start lg:items-center bg-[#0f172a] p-6 rounded-lg border border-[#e5e7eb]/10 gap-4">
        <div>
          <h1 className="text-xl font-bold tracking-wider uppercase text-[#f8fafc]">
            Executive Command Center
          </h1>
          <p className="text-xs text-slate-400 font-semibold mt-1">
            SustainOCPM Enterprise Governance &amp; Carbon Ledger
          </p>
        </div>

        {/* Global Selectors */}
        <div className="flex flex-wrap items-center gap-4 w-full lg:w-auto">
          {/* Org Selector */}
          <div className="flex flex-col">
            <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">Organization</span>
            <select
              className="px-2.5 py-1.5 border border-[#e5e7eb]/10 rounded bg-[#111827] text-xs text-[#f8fafc] font-bold outline-none cursor-pointer"
              value={activeOrg?.id || ""}
              onChange={(e) => {
                const selected = organizations.find((o) => o.id === e.target.value);
                if (selected) selectOrg(selected);
              }}
            >
              {organizations.map((org) => (
                <option key={org.id} value={org.id}>{org.name}</option>
              ))}
              {organizations.length === 0 && <option value="">No Orgs</option>}
            </select>
          </div>

          {/* Workspace Selector */}
          <div className="flex flex-col">
            <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">Workspace</span>
            <select
              className="px-2.5 py-1.5 border border-[#e5e7eb]/10 rounded bg-[#111827] text-xs text-[#f8fafc] font-bold outline-none cursor-pointer"
              value={activeWorkspace?.id || ""}
              onChange={(e) => {
                const selected = workspaces.find((w) => w.id === e.target.value);
                if (selected) selectWorkspace(selected);
              }}
            >
              {workspaces.map((ws) => (
                <option key={ws.id} value={ws.id}>{ws.name}</option>
              ))}
              {workspaces.length === 0 && <option value="">No Workspaces</option>}
            </select>
          </div>

          {/* Project Selector */}
          <div className="flex flex-col">
            <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">Project</span>
            <select
              className="px-2.5 py-1.5 border border-[#e5e7eb]/10 rounded bg-[#111827] text-xs text-[#f8fafc] font-bold outline-none cursor-pointer"
              value={selectedProjectId || ""}
              onChange={(e) => setSelectedProjectId(e.target.value || null)}
            >
              <option value="">Select Project</option>
              {projects.map((proj) => (
                <option key={proj.id} value={proj.id}>{proj.name}</option>
              ))}
            </select>
          </div>

          {/* Analysis Selector */}
          <div className="flex flex-col">
            <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider mb-1">Active Analysis *</span>
            <select
              className="px-2.5 py-1.5 border border-[#4f46e5]/50 bg-[#0f172a] text-slate-200 rounded text-xs font-bold outline-none cursor-pointer"
              value={selectedAnalysisId || ""}
              onChange={(e) => setSelectedAnalysisId(e.target.value || null)}
              disabled={loadingAnalyses}
            >
              <option value="">Select Analysis</option>
              {analyses.map((ana) => (
                <option key={ana.id} value={ana.id}>
                  Version {ana.analysis_version}
                </option>
              ))}
            </select>
          </div>

          {/* Refresh Button */}
          <div className="flex items-end pt-4">
            <button
              onClick={handleRefreshAll}
              className="p-2 border border-[#e5e7eb]/10 hover:bg-[#0f172a] text-slate-400 rounded cursor-pointer transition-all"
              title="Refresh Dashboard"
            >
              <RefreshCw className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* AI Health Status Widget */}
        <div className="flex items-center gap-3 bg-[#111827] border border-[#e5e7eb]/10 px-4 py-2.5 rounded">
          <div className="relative flex h-3 w-3">
            <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 bg-emerald-400`}></span>
            <span className={`relative inline-flex rounded-full h-3 w-3 bg-emerald-500`}></span>
          </div>
          <div className="text-left">
            <div className="flex items-center gap-1.5">
              <span className="text-xs font-bold text-slate-200">{health.provider || "OLLAMA"}</span>
            </div>
            <div className="text-[9px] text-slate-500 font-mono">Model: {health.model || "qwen3:8b"}</div>
          </div>
        </div>
      </header>

      {/* Warning Alert if no active analysis context */}
      {!selectedAnalysisId && (
        <div className="bg-[#0f172a] border border-amber-900/50 rounded-lg p-5 flex items-start gap-3.5">
          <AlertCircle className="h-5 w-5 text-amber-500 shrink-0 mt-0.5" />
          <div>
            <h4 className="text-sm font-bold text-slate-200">Analysis Context Required</h4>
            <p className="text-xs text-slate-400 mt-1 leading-relaxed">
              Sustainability insights, carbon hotspots, and ESG audits are calculation-bound. Please select an Active Analysis version from the dropdown menu above.
            </p>
          </div>
        </div>
      )}

      {selectedAnalysisId && (
        <>
          {/* Section 1 — Executive KPI Ledger */}
          <KPIStrip
            esgScore={esgScoreVal}
            sustainabilityConformance={sustainabilityConformanceVal}
            carbonFitness={carbonFitnessVal}
            processFitness={processFitnessVal}
            budgetUtilization={budgetUtilizationVal}
            loading={loadingConformance || loadingCarbonFitness}
          />

          {/* Section 5 — Executive AI Summary */}
          <ExecutiveSummary
            esgScore={esgScoreVal}
            sustainabilityConformance={sustainabilityConformanceVal}
            carbonFitness={carbonFitnessVal}
            processFitness={processFitnessVal}
            budgetUtilization={budgetUtilizationVal}
            deviations={conformanceData?.deviations || []}
            loading={loadingConformance || loadingCarbonFitness}
          />

          {/* Section 2 & 3 — Risk Register and Carbon Hotspots */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7">
              <RiskTable
                deviations={conformanceData?.deviations || []}
                loading={loadingConformance}
              />
            </div>
            <div className="lg:col-span-5">
              <CarbonHotspots
                hotspots={carbonFitnessData?.hotspots || []}
                loading={loadingCarbonFitness}
              />
            </div>
          </div>

          {/* Section 4 — Digital Twin Recommendations */}
          <TwinRecommendations
            bestCarbon={twinBestData?.best_carbon_strategy || null}
            bestEsg={twinBestData?.best_esg_strategy || null}
            bestBalanced={twinBestData?.best_balanced_strategy || null}
            loading={loadingTwin}
          />
        </>
      )}

    </div>
  );
}
