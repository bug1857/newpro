"use client";

import React, { useState, useEffect } from "react";
import { useAuth } from "../../../context/AuthContext";
import { Card } from "../../../components/Card";
import { Button } from "../../../components/Button";
import { Input } from "../../../components/Input";
import ReactFlow, { MiniMap, Controls, Background } from "reactflow";
import "reactflow/dist/style.css";

interface DatasetResponse {
  id: string;
  workspace_id: string;
  name: string;
  file_size: number;
  status: string;
  dataset_type: string;
  version: number;
  is_archived: boolean;
  is_deleted: boolean;
  uploaded_at: string;
}

interface AnalysisResponse {
  id: string;
  tenant_id: string;
  workspace_id: string;
  project_id: string;
  dataset_id: string;
  analysis_version: number;
  parent_analysis_id: string | null;
  status: string;
  created_by: string | null;
  created_at: string;
  completed_at: string | null;
  archived_at: string | null;
}

interface AnalysisSummary {
  id: string;
  tenant_id: string;
  workspace_id: string;
  project_id: string;
  dataset_id: string;
  analysis_version: number;
  parent_analysis_id: string | null;
  status: string;
  created_by: string | null;
  created_at: string;
  completed_at: string | null;
  archived_at: string | null;
  summary_metrics: {
    total_events: number;
    total_cases: number;
    total_activities: number;
    average_case_length: number;
    average_throughput_time: number;
    object_centric_summary?: {
      object_types: string[];
      total_objects: number;
      event_object_relationships: number;
      object_interaction_count: number;
    };
  } | null;
}

export default function ProcessPage() {
  const { token, activeWorkspace, projects } = useAuth();

  // Selected contexts
  const [selectedProjectId, setSelectedProjectId] = useState<string>("");
  const [selectedDatasetId, setSelectedDatasetId] = useState<string>("");

  // Datasets list
  const [datasets, setDatasets] = useState<DatasetResponse[]>([]);
  const [loadingDatasets, setLoadingDatasets] = useState(false);

  // Analyses History
  const [history, setHistory] = useState<AnalysisResponse[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(false);

  // Selected Analysis details
  const [activeAnalysisId, setActiveAnalysisId] = useState<string | null>(null);
  const [summary, setSummary] = useState<AnalysisSummary | null>(null);
  const [variants, setVariants] = useState<any[]>([]);
  const [bottlenecks, setBottlenecks] = useState<any[]>([]);
  const [graphData, setGraphData] = useState<any | null>(null);

  // States
  const [runningAnalysis, setRunningAnalysis] = useState(false);
  const [loadingDetails, setLoadingDetails] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<string>("graph"); // "graph" | "variants" | "bottlenecks"

  // React Flow elements
  const [rfNodes, setRfNodes] = useState<any[]>([]);
  const [rfEdges, setRfEdges] = useState<any[]>([]);
  const [selectedNode, setSelectedNode] = useState<any | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<any | null>(null);

  // Variant table controls
  const [variantPage, setVariantPage] = useState(1);
  const [variantSortBy, setVariantSortBy] = useState<"frequency" | "percentage" | "length">("frequency");
  const [variantSortOrder, setVariantSortOrder] = useState<"asc" | "desc">("desc");

  // Bottleneck table controls
  const [bottleneckSearch, setBottleneckSearch] = useState("");
  const [bottleneckSortBy, setBottleneckSortBy] = useState<"average_wait_time" | "occurrence_count">("average_wait_time");
  const [bottleneckSortOrder, setBottleneckSortOrder] = useState<"asc" | "desc">("desc");

  // Load preferences from localStorage on mount
  useEffect(() => {
    const lastDataset = localStorage.getItem("sustainocpm_last_dataset_id");
    const lastProject = localStorage.getItem("sustainocpm_last_project_id");
    const lastTab = localStorage.getItem("sustainocpm_last_tab");

    if (lastDataset) setSelectedDatasetId(lastDataset);
    if (lastProject) setSelectedProjectId(lastProject);
    if (lastTab) setActiveTab(lastTab);
  }, []);

  // Fetch datasets when activeWorkspace or token changes
  const fetchDatasets = async () => {
    if (!activeWorkspace || !token) return;
    setLoadingDatasets(true);
    try {
      const res = await fetch(`http://localhost:8000/api/ingestion/datasets?workspace_id=${activeWorkspace.id}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setDatasets(data);
      }
    } catch (err) {
      console.error("Error fetching datasets", err);
    } finally {
      setLoadingDatasets(false);
    }
  };

  // Fetch history when workspace, project, or token changes
  const fetchHistory = async () => {
    if (!activeWorkspace || !token) return;
    setLoadingHistory(true);
    try {
      let url = `http://localhost:8000/api/process/history?workspace_id=${activeWorkspace.id}`;
      if (selectedProjectId) {
        url += `&project_id=${selectedProjectId}`;
      }
      const res = await fetch(url, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setHistory(data);
      }
    } catch (err) {
      console.error("Error fetching history", err);
    } finally {
      setLoadingHistory(false);
    }
  };

  useEffect(() => {
    if (activeWorkspace && token) {
      fetchDatasets();
      fetchHistory();
    } else {
      setDatasets([]);
      setHistory([]);
    }
  }, [activeWorkspace, token]);

  useEffect(() => {
    if (activeWorkspace && token) {
      fetchHistory();
    }
  }, [selectedProjectId]);

  // Fetch analysis detailed data
  const loadAnalysisDetails = async (analysisId: string) => {
    if (!token) return;
    setLoadingDetails(false);
    setError(null);
    setSelectedNode(null);
    setSelectedEdge(null);
    try {
      setLoadingDetails(true);
      // Fetch summary
      const sumRes = await fetch(`http://localhost:8000/api/process/${analysisId}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!sumRes.ok) {
        const errData = await sumRes.json();
        throw new Error(errData.detail || "Failed to load analysis summary");
      }
      const summaryData = await sumRes.json();
      setSummary(summaryData);

      if (summaryData.status === "failed") {
        setVariants([]);
        setBottlenecks([]);
        setGraphData(null);
        setRfNodes([]);
        setRfEdges([]);
        return;
      }

      // Fetch variants
      const varRes = await fetch(`http://localhost:8000/api/process/${analysisId}/variants`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (varRes.ok) {
        setVariants(await varRes.json());
      }

      // Fetch bottlenecks
      const botRes = await fetch(`http://localhost:8000/api/process/${analysisId}/bottlenecks`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (botRes.ok) {
        setBottlenecks(await botRes.json());
      }

      // Fetch graph
      const graphRes = await fetch(`http://localhost:8000/api/process/${analysisId}/graph`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (graphRes.ok) {
        const graph = await graphRes.json();
        setGraphData(graph);

        // Compute circular layout coordinates for React Flow nodes
        const N = graph.nodes.length;
        const centerX = 300;
        const centerY = 250;
        const radius = N > 5 ? 200 : 150;

        const nodesMapped = graph.nodes.map((node: any, idx: number) => {
          const angle = (2 * Math.PI * idx) / N - Math.PI / 2;
          return {
            id: node.id,
            data: { label: node.label || node.id },
            position: {
              x: centerX + radius * Math.cos(angle),
              y: centerY + radius * Math.sin(angle),
            },
            style: {
              background: "#ffffff",
              border: "2px solid #3b82f6",
              borderRadius: "8px",
              padding: "8px 12px",
              color: "#1e293b",
              fontSize: "12px",
              fontWeight: "600",
              width: 150,
              textAlign: "center",
              boxShadow: "0 4px 6px -1px rgba(0, 0, 0, 0.05)",
            },
          };
        });

        const edgesMapped = graph.edges.map((edge: any, idx: number) => ({
          id: `e-${idx}`,
          source: edge.source,
          target: edge.target,
          label: `${edge.frequency}`,
          animated: true,
          style: { stroke: "#3b82f6", strokeWidth: 2 },
          labelBgStyle: { fill: "#f8fafc", fillOpacity: 0.8 },
          labelStyle: { fill: "#1e3a8a", fontWeight: "bold", fontSize: 10 },
          markerEnd: {
            type: "arrow",
            color: "#3b82f6",
          },
        }));

        setRfNodes(nodesMapped);
        setRfEdges(edgesMapped);
      }
    } catch (err: any) {
      setError(err.message || "Failed loading process analysis metrics.");
    } finally {
      setLoadingDetails(false);
    }
  };

  useEffect(() => {
    if (activeAnalysisId) {
      loadAnalysisDetails(activeAnalysisId);
    } else {
      setSummary(null);
      setVariants([]);
      setBottlenecks([]);
      setGraphData(null);
      setRfNodes([]);
      setRfEdges([]);
    }
  }, [activeAnalysisId]);

  // Handle run discovery trigger
  const handleRunAnalysis = async () => {
    if (!activeWorkspace || !selectedProjectId || !selectedDatasetId || !token) return;
    setRunningAnalysis(true);
    setError(null);
    setActiveAnalysisId(null);
    try {
      const res = await fetch("http://localhost:8000/api/process/discover", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          workspace_id: activeWorkspace.id,
          project_id: selectedProjectId,
          dataset_id: selectedDatasetId,
        }),
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || "Process discovery execution failed.");
      }

      const data = await res.json();
      setActiveAnalysisId(data.id);
      fetchHistory();
    } catch (err: any) {
      setError(err.message || "An error occurred during process discovery.");
    } finally {
      setRunningAnalysis(false);
    }
  };

  // UI preferences persistence helpers
  const handleDatasetChange = (val: string) => {
    setSelectedDatasetId(val);
    if (val) {
      localStorage.setItem("sustainocpm_last_dataset_id", val);
    } else {
      localStorage.removeItem("sustainocpm_last_dataset_id");
    }
  };

  const handleProjectChange = (val: string) => {
    setSelectedProjectId(val);
    if (val) {
      localStorage.setItem("sustainocpm_last_project_id", val);
    } else {
      localStorage.removeItem("sustainocpm_last_project_id");
    }
  };

  const handleTabChange = (val: string) => {
    setActiveTab(val);
    localStorage.setItem("sustainocpm_last_tab", val);
  };

  // Helper formatting for durations
  const formatThroughput = (seconds: number) => {
    if (!seconds) return "0s";
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    const s = Math.floor(seconds % 60);
    if (h > 0) return `${h}h ${m}m`;
    if (m > 0) return `${m}m ${s}s`;
    return `${s}s`;
  };

  // Variants calculations
  const sortedVariants = [...variants].sort((a, b) => {
    let valA = a[variantSortBy];
    let valB = b[variantSortBy];
    if (variantSortBy === "length") {
      valA = a.activity_sequence?.length || 0;
      valB = b.activity_sequence?.length || 0;
    }
    if (valA < valB) return variantSortOrder === "asc" ? -1 : 1;
    if (valA > valB) return variantSortOrder === "asc" ? 1 : -1;
    return 0;
  });

  const variantItemsPerPage = 5;
  const totalPages = Math.ceil(sortedVariants.length / variantItemsPerPage);
  const paginatedVariants = sortedVariants.slice(
    (variantPage - 1) * variantItemsPerPage,
    variantPage * variantItemsPerPage
  );

  // Bottlenecks calculations
  const filteredBottlenecks = bottlenecks.filter((b) =>
    b.activity_name?.toLowerCase().includes(bottleneckSearch.toLowerCase())
  );

  const sortedBottlenecks = [...filteredBottlenecks].sort((a, b) => {
    const valA = a[bottleneckSortBy];
    const valB = b[bottleneckSortBy];
    if (valA < valB) return bottleneckSortOrder === "asc" ? -1 : 1;
    if (valA > valB) return bottleneckSortOrder === "asc" ? 1 : -1;
    return 0;
  });

  // Empty states checking
  const noWorkspace = !activeWorkspace;
  const readyToRun = selectedProjectId && selectedDatasetId && !runningAnalysis;

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-black text-gray-900 tracking-tight">Process Discovery</h1>
          <p className="text-gray-500 font-medium mt-1 font-semibold">
            Discover workflow structures and bottlenecks from event log models
          </p>
        </div>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 text-sm p-4 rounded-md font-semibold">
          {error}
        </div>
      )}

      {noWorkspace ? (
        <Card title="Workspace Context Required">
          <p className="text-sm text-gray-500 font-semibold">
            Please select or create a Workspace from the sidebar switchers to access process discovery.
          </p>
        </Card>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Sidebar Panel: Dataset & Project Selector and History */}
          <div className="lg:col-span-1 space-y-6">
            <Card title="Analysis Parameters">
              <div className="space-y-4">
                {/* Project Selector */}
                <div>
                  <label className="block text-xs font-bold text-gray-500 uppercase tracking-wider mb-1">
                    Select Project
                  </label>
                  <select
                    className="w-full px-3 py-2 border border-gray-200 rounded-md text-sm text-gray-800 bg-white"
                    value={selectedProjectId}
                    onChange={(e) => handleProjectChange(e.target.value)}
                  >
                    <option value="">-- Choose Project --</option>
                    {projects.map((proj) => (
                      <option key={proj.id} value={proj.id}>
                        {proj.name} {proj.is_archived ? "(Archived)" : ""}
                      </option>
                    ))}
                  </select>
                </div>

                {/* Dataset Selector */}
                <div>
                  <label className="block text-xs font-bold text-gray-500 uppercase tracking-wider mb-1">
                    Select Dataset
                  </label>
                  <select
                    className="w-full px-3 py-2 border border-gray-200 rounded-md text-sm text-gray-800 bg-white"
                    value={selectedDatasetId}
                    onChange={(e) => handleDatasetChange(e.target.value)}
                  >
                    <option value="">-- Choose Dataset --</option>
                    {datasets.map((ds) => (
                      <option key={ds.id} value={ds.id} disabled={ds.status !== "ready"}>
                        {ds.name} ({ds.status === "ready" ? "Ready" : "Mapping required"})
                      </option>
                    ))}
                  </select>
                </div>

                <Button
                  className="w-full justify-center py-2.5 font-bold"
                  onClick={handleRunAnalysis}
                  disabled={!readyToRun}
                >
                  {runningAnalysis ? "Running Discovery..." : "Run Process Discovery"}
                </Button>
              </div>
            </Card>

            {/* Analysis History Panel */}
            <Card title="Analysis History">
              {loadingHistory ? (
                <div className="text-center py-4">
                  <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-blue-600 mx-auto"></div>
                </div>
              ) : history.length === 0 ? (
                <p className="text-xs text-gray-500 text-center py-4 font-medium">
                  No previous runs in this project context.
                </p>
              ) : (
                <div className="max-h-[300px] overflow-y-auto space-y-2 pr-1">
                  {history.map((hist) => (
                    <div
                      key={hist.id}
                      className={`p-3 rounded border text-xs cursor-pointer transition-all flex justify-between items-center ${
                        activeAnalysisId === hist.id
                          ? "bg-blue-50 border-blue-200 text-blue-800"
                          : "bg-white border-gray-100 text-gray-600 hover:bg-gray-50"
                      }`}
                      onClick={() => setActiveAnalysisId(hist.id)}
                    >
                      <div>
                        <p className="font-bold">Version {hist.analysis_version}</p>
                        <p className="text-[10px] text-gray-400">
                          {new Date(hist.created_at).toLocaleString()}
                        </p>
                      </div>
                      <span
                        className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                          hist.status === "completed"
                            ? "bg-green-100 text-green-800"
                            : hist.status === "failed"
                            ? "bg-red-100 text-red-800"
                            : "bg-yellow-100 text-yellow-800"
                        }`}
                      >
                        {hist.status}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>

          {/* Main Panel: Results Display */}
          <div className="lg:col-span-2 space-y-6">
            {runningAnalysis || loadingDetails ? (
              <div className="border border-gray-200 rounded-lg p-16 text-center bg-white shadow-sm flex flex-col items-center justify-center min-h-[400px]">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mb-6"></div>
                <h3 className="text-lg font-bold text-gray-800 mb-2">Analyzing Dataset Log...</h3>
                <p className="text-sm text-gray-500 font-medium max-w-sm">
                  Calculating process trees, extracting variants, and computing waiting delays.
                </p>
              </div>
            ) : !summary ? (
              <div className="border border-gray-200 rounded-lg p-16 text-center bg-white shadow-sm flex flex-col items-center justify-center min-h-[400px]">
                <p className="text-sm font-bold text-gray-500 mb-2">No Analysis Selected</p>
                <p className="text-xs text-gray-400 max-w-sm">
                  Choose a project, select a ready dataset, and click "Run Process Discovery" or choose a historical run to display.
                </p>
              </div>
            ) : summary.status === "failed" ? (
              <div className="border border-red-200 rounded-lg p-16 text-center bg-red-50/50 shadow-sm flex flex-col items-center justify-center min-h-[400px]">
                <h3 className="text-lg font-bold text-red-800 mb-2">Process Analysis Failed</h3>
                <p className="text-sm text-red-600 font-medium max-w-md">
                  This execution failed during event mining. Please review dataset columns and mapped structures.
                </p>
              </div>
            ) : (
              <div className="space-y-6">
                {/* 1. Summary Cards */}
                <div>
                  <h3 className="text-sm font-bold text-gray-500 uppercase tracking-wider mb-3">
                    Discovery Metrics Summary
                  </h3>
                  <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
                    <div className="bg-white border border-gray-150 rounded-lg p-4 shadow-sm">
                      <p className="text-xs text-gray-400 font-semibold uppercase">Total Events</p>
                      <p className="text-xl font-black text-gray-800 mt-1">
                        {summary.summary_metrics?.total_events || 0}
                      </p>
                    </div>
                    <div className="bg-white border border-gray-150 rounded-lg p-4 shadow-sm">
                      <p className="text-xs text-gray-400 font-semibold uppercase">Total Cases</p>
                      <p className="text-xl font-black text-gray-800 mt-1">
                        {summary.summary_metrics?.total_cases || 0}
                      </p>
                    </div>
                    <div className="bg-white border border-gray-150 rounded-lg p-4 shadow-sm">
                      <p className="text-xs text-gray-400 font-semibold uppercase">Activities</p>
                      <p className="text-xl font-black text-gray-800 mt-1">
                        {summary.summary_metrics?.total_activities || 0}
                      </p>
                    </div>
                    <div className="bg-white border border-gray-150 rounded-lg p-4 shadow-sm">
                      <p className="text-xs text-gray-400 font-semibold uppercase">Case Length</p>
                      <p className="text-xl font-black text-gray-800 mt-1">
                        {summary.summary_metrics?.average_case_length?.toFixed(1) || "0.0"}
                      </p>
                    </div>
                    <div className="bg-white border border-gray-150 rounded-lg p-4 shadow-sm col-span-2 md:col-span-1">
                      <p className="text-xs text-gray-400 font-semibold uppercase">Avg Throughput</p>
                      <p className="text-xl font-black text-gray-800 mt-1">
                        {formatThroughput(summary.summary_metrics?.average_throughput_time || 0)}
                      </p>
                    </div>
                  </div>
                </div>

                {/* 2. Object-Centric Summary Panel */}
                {summary.summary_metrics?.object_centric_summary && (
                  <Card title="Object-Centric Process Summary">
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                      <div className="border-r border-gray-100 pr-4">
                        <p className="text-xs text-gray-400 font-semibold uppercase">Object Types</p>
                        <p className="text-lg font-black text-gray-800 mt-1 truncate">
                          {summary.summary_metrics.object_centric_summary.object_types?.length > 0
                            ? summary.summary_metrics.object_centric_summary.object_types.join(", ")
                            : "None"}
                        </p>
                      </div>
                      <div className="border-r border-gray-100 px-4">
                        <p className="text-xs text-gray-400 font-semibold uppercase">Total Objects</p>
                        <p className="text-lg font-black text-gray-800 mt-1">
                          {summary.summary_metrics.object_centric_summary.total_objects || 0}
                        </p>
                      </div>
                      <div className="border-r border-gray-100 px-4">
                        <p className="text-xs text-gray-400 font-semibold uppercase">Event-Object Links</p>
                        <p className="text-lg font-black text-gray-800 mt-1">
                          {summary.summary_metrics.object_centric_summary.event_object_relationships || 0}
                        </p>
                      </div>
                      <div className="pl-4">
                        <p className="text-xs text-gray-400 font-semibold uppercase">Object Interactions</p>
                        <p className="text-lg font-black text-gray-800 mt-1">
                          {summary.summary_metrics.object_centric_summary.object_interaction_count || 0}
                        </p>
                      </div>
                    </div>
                  </Card>
                )}

                {/* Tab Switcher */}
                <div className="border-b border-gray-200 flex space-x-4">
                  <button
                    className={`pb-2 text-sm font-bold border-b-2 transition-all ${
                      activeTab === "graph"
                        ? "border-blue-600 text-blue-600"
                        : "border-transparent text-gray-500 hover:text-gray-800"
                    }`}
                    onClick={() => handleTabChange("graph")}
                  >
                    Process Graph
                  </button>
                  <button
                    className={`pb-2 text-sm font-bold border-b-2 transition-all ${
                      activeTab === "variants"
                        ? "border-blue-600 text-blue-600"
                        : "border-transparent text-gray-500 hover:text-gray-800"
                    }`}
                    onClick={() => handleTabChange("variants")}
                  >
                    Variant Explorer
                  </button>
                  <button
                    className={`pb-2 text-sm font-bold border-b-2 transition-all ${
                      activeTab === "bottlenecks"
                        ? "border-blue-600 text-blue-600"
                        : "border-transparent text-gray-500 hover:text-gray-800"
                    }`}
                    onClick={() => handleTabChange("bottlenecks")}
                  >
                    Bottleneck Explorer
                  </button>
                </div>

                {/* 3. Process Graph View (React Flow) */}
                {activeTab === "graph" && (
                  <div className="space-y-4">
                    <div className="border border-gray-200 rounded-lg bg-gray-50/50 shadow-sm relative h-[500px]">
                      {rfNodes.length > 0 ? (
                        <ReactFlow
                          nodes={rfNodes}
                          edges={rfEdges}
                          fitView
                          onNodeClick={(_, node) => {
                            setSelectedNode(node);
                            setSelectedEdge(null);
                          }}
                          onEdgeClick={(_, edge) => {
                            setSelectedEdge(edge);
                            setSelectedNode(null);
                          }}
                        >
                          <MiniMap />
                          <Controls />
                          <Background color="#cbd5e1" gap={16} />
                        </ReactFlow>
                      ) : (
                        <div className="flex items-center justify-center h-full">
                          <p className="text-sm text-gray-500">No graph data found for this analysis run.</p>
                        </div>
                      )}
                    </div>

                    {/* Node / Edge details panel */}
                    {(selectedNode || selectedEdge) && (
                      <Card title="Discovery Selection Inspector">
                        {selectedNode && (
                          <div>
                            <p className="text-xs text-gray-400 font-bold uppercase">Activity Name</p>
                            <p className="text-base font-bold text-gray-800">{selectedNode.data.label}</p>
                            <p className="text-xs text-gray-400 mt-2 font-bold uppercase">Node ID</p>
                            <p className="text-xs text-gray-600 font-mono">{selectedNode.id}</p>
                          </div>
                        )}
                        {selectedEdge && (
                          <div>
                            <p className="text-xs text-gray-400 font-bold uppercase">Transition Link</p>
                            <p className="text-sm font-bold text-gray-800">
                              {selectedEdge.source} &rarr; {selectedEdge.target}
                            </p>
                            <p className="text-xs text-gray-400 mt-2 font-bold uppercase">Transition Frequency</p>
                            <p className="text-base font-black text-blue-700">{selectedEdge.label} times</p>
                          </div>
                        )}
                      </Card>
                    )}
                  </div>
                )}

                {/* 4. Variant Explorer */}
                {activeTab === "variants" && (
                  <Card title="Process Variant Lineage Explorer">
                    {variants.length === 0 ? (
                      <p className="text-sm text-gray-500 text-center py-6">No variant data extracted.</p>
                    ) : (
                      <div className="space-y-4">
                        <div className="overflow-x-auto">
                          <table className="w-full text-left border-collapse">
                            <thead>
                              <tr className="border-b border-gray-200 bg-gray-50 text-xs text-gray-400 font-bold uppercase">
                                <th className="p-3">Variant Name</th>
                                <th
                                  className="p-3 cursor-pointer hover:text-gray-700 select-none"
                                  onClick={() => {
                                    setVariantSortBy("frequency");
                                    setVariantSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
                                  }}
                                >
                                  Frequency {variantSortBy === "frequency" ? (variantSortOrder === "asc" ? "↑" : "↓") : ""}
                                </th>
                                <th
                                  className="p-3 cursor-pointer hover:text-gray-700 select-none"
                                  onClick={() => {
                                    setVariantSortBy("percentage");
                                    setVariantSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
                                  }}
                                >
                                  Percentage {variantSortBy === "percentage" ? (variantSortOrder === "asc" ? "↑" : "↓") : ""}
                                </th>
                                <th className="p-3">Sequence Path</th>
                              </tr>
                            </thead>
                            <tbody>
                              {paginatedVariants.map((v, i) => (
                                <tr key={v.id || i} className="border-b border-gray-100 text-sm hover:bg-gray-50/50">
                                  <td className="p-3 font-semibold text-gray-700">{v.variant_name}</td>
                                  <td className="p-3 font-bold text-gray-900">{v.frequency}</td>
                                  <td className="p-3 font-bold text-gray-900">{v.percentage.toFixed(1)}%</td>
                                  <td className="p-3">
                                    <div className="flex flex-wrap gap-1 items-center">
                                      {v.activity_sequence?.map((act: string, idx: number) => (
                                        <React.Fragment key={idx}>
                                          <span className="px-2 py-0.5 bg-gray-100 text-[11px] text-gray-600 rounded font-medium">
                                            {act}
                                          </span>
                                          {idx < v.activity_sequence.length - 1 && (
                                            <span className="text-gray-400 text-xs font-mono">&rarr;</span>
                                          )}
                                        </React.Fragment>
                                      ))}
                                    </div>
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>

                        {/* Pagination controls */}
                        {totalPages > 1 && (
                          <div className="flex justify-between items-center text-xs mt-4">
                            <span className="text-gray-500 font-semibold">
                              Page {variantPage} of {totalPages}
                            </span>
                            <div className="flex gap-2">
                              <Button
                                variant="outline"
                                className="py-1 px-3"
                                onClick={() => setVariantPage((prev) => Math.max(1, prev - 1))}
                                disabled={variantPage === 1}
                              >
                                Previous
                              </Button>
                              <Button
                                variant="outline"
                                className="py-1 px-3"
                                onClick={() => setVariantPage((prev) => Math.min(totalPages, prev + 1))}
                                disabled={variantPage === totalPages}
                              >
                                Next
                              </Button>
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </Card>
                )}

                {/* 5. Bottleneck Explorer */}
                {activeTab === "bottlenecks" && (
                  <Card title="Activity Bottleneck Analysis">
                    <div className="space-y-4">
                      {/* Search Bar */}
                      <Input
                        placeholder="Filter by activity name..."
                        value={bottleneckSearch}
                        onChange={(e) => setBottleneckSearch(e.target.value)}
                      />

                      {bottlenecks.length === 0 ? (
                        <p className="text-sm text-gray-500 text-center py-6">No bottleneck data calculated.</p>
                      ) : (
                        <div className="overflow-x-auto">
                          <table className="w-full text-left border-collapse">
                            <thead>
                              <tr className="border-b border-gray-200 bg-gray-50 text-xs text-gray-400 font-bold uppercase">
                                <th className="p-3">Activity</th>
                                <th
                                  className="p-3 cursor-pointer hover:text-gray-700 select-none"
                                  onClick={() => {
                                    setBottleneckSortBy("average_wait_time");
                                    setBottleneckSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
                                  }}
                                >
                                  Average Wait Time {bottleneckSortBy === "average_wait_time" ? (bottleneckSortOrder === "asc" ? "↑" : "↓") : ""}
                                </th>
                                <th
                                  className="p-3 cursor-pointer hover:text-gray-700 select-none"
                                  onClick={() => {
                                    setBottleneckSortBy("occurrence_count");
                                    setBottleneckSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
                                  }}
                                >
                                  Occurrence Count {bottleneckSortBy === "occurrence_count" ? (bottleneckSortOrder === "asc" ? "↑" : "↓") : ""}
                                </th>
                              </tr>
                            </thead>
                            <tbody>
                              {sortedBottlenecks.map((b, i) => (
                                <tr key={b.id || i} className="border-b border-gray-100 text-sm hover:bg-gray-50/50">
                                  <td className="p-3 font-semibold text-gray-700">{b.activity_name}</td>
                                  <td className="p-3 font-bold text-red-600">
                                    {formatThroughput(b.average_wait_time)}
                                  </td>
                                  <td className="p-3 font-bold text-gray-950">{b.occurrence_count}</td>
                                </tr>
                              ))}
                              {sortedBottlenecks.length === 0 && (
                                <tr>
                                  <td colSpan={3} className="text-center py-4 text-xs text-gray-500">
                                    No activities match your filter.
                                  </td>
                                </tr>
                              )}
                            </tbody>
                          </table>
                        </div>
                      )}
                    </div>
                  </Card>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
