"use client";

import React, { useState, useEffect } from "react";
import { useAuth } from "../../../context/AuthContext";
import { Card } from "../../../components/Card";
import { Button } from "../../../components/Button";
import { Input } from "../../../components/Input";
import { Modal } from "../../../components/Modal";
import { useCopilot } from "../../../context/CopilotContext";

// Interface definitions based on API schemas

interface ReferenceModel {
  id: string;
  tenant_id: string;
  workspace_id: string;
  project_id: string;
  model_name: string;
  version: number;
  parent_model_id: string | null;
  status: string;
  model_definition: {
    format: string;
    content: string;
    carbon_budget: number;
  };
  created_at: string;
}

interface AnalysisRun {
  id: string;
  tenant_id: string;
  workspace_id: string;
  project_id: string;
  dataset_id: string;
  analysis_version: number;
  status: string;
  created_at: string;
  completed_at: string | null;
}

interface ConformanceResult {
  id: string;
  analysis_id: string;
  fitness_score: number;
  precision_score: number;
  carbon_fitness_score: number;
  carbon_budget: number;
  actual_emissions: number;
  excess_emissions: number;
  budget_exceeded: boolean;
  conformance_method: string | null;
  execution_time_ms: number | null;
  diagnostic_trace_count: number | null;
  non_conforming_trace_count: number | null;
  reference_model_version: number | null;
  reference_model_id: string | null;
}

interface Deviation {
  id: string;
  case_id: string;
  activity_name: string;
  deviation_type: string;
  expected_transition: string | null;
  actual_transition: string | null;
  severity: string;
  created_at: string;
}

interface Hotspot {
  id: string;
  activity_name: string;
  emissions: number;
  contribution_percentage: number;
  severity: string;
}

interface CarbonAttribution {
  id: string;
  activity_name: string;
  emissions: number;
}

interface VariantEmission {
  id: string;
  variant_name: string;
  frequency: number;
  percentage: number;
  activity_sequence: string[];
  total_emissions: number;
  emissions_per_execution: number;
}

const API_URL = "http://localhost:8000/api";

const STANDARD_ACTIVITIES = [
  "Create Purchase Order",
  "Approve Purchase Order",
  "Send To Supplier",
  "Receive Goods",
  "Invoice Processing",
  "Quality Inspection",
  "ESG Verification",
  "Payment Release"
];

function compileToPnml(activities: string[]): string {
  let xml = '<?xml version="1.0" encoding="UTF-8"?>\n';
  xml += '<pnml>\n';
  xml += '  <net id="net1" type="http://www.pnml.org/version-2009/grammar/pnmlcoremodel">\n';
  xml += '    <page id="page0">\n';
  xml += '      <place id="p_start">\n';
  xml += '        <name><text>p_start</text></name>\n';
  xml += '        <initialMarking><text>1</text></initialMarking>\n';
  xml += '      </place>\n';
  xml += '      <place id="p_end">\n';
  xml += '        <name><text>p_end</text></name>\n';
  xml += '      </place>\n';
  
  // Places
  for (let i = 0; i < activities.length - 1; i++) {
    xml += `      <place id="p_${i}">\n`;
    xml += `        <name><text>p_${i}</text></name>\n`;
    xml += `      </place>\n`;
  }
  
  // Transitions
  activities.forEach((act, i) => {
    const escapedAct = act
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&apos;");
    xml += `      <transition id="t_${i}"><name><text>${escapedAct}</text></name></transition>\n`;
  });
  
  // Arcs
  if (activities.length > 0) {
    xml += '      <arc id="a_start" source="p_start" target="t_0"/>\n';
    for (let i = 0; i < activities.length - 1; i++) {
      xml += `      <arc id="a_t_${i}_p" source="t_${i}" target="p_${i}"/>\n`;
      xml += `      <arc id="a_p_t_${i+1}" source="p_${i}" target="t_${i+1}"/>\n`;
    }
    xml += `      <arc id="a_end" source="t_${activities.length - 1}" target="p_end"/>\n`;
  }
  
  xml += '    </page>\n';
  xml += '    <finalmarkings>\n';
  xml += '      <marking>\n';
  xml += '        <place idref="p_end">\n';
  xml += '          <text>1</text>\n';
  xml += '        </place>\n';
  xml += '      </marking>\n';
  xml += '    </finalmarkings>\n';
  xml += '  </net>\n';
  xml += '</pnml>';
  return xml;
}

export default function ConformancePage() {
  const { token, activeWorkspace, projects } = useAuth();


  // State: Context Selectors
  const {
    selectedProjectId,
    setSelectedProjectId,
    selectedAnalysisId,
    setSelectedAnalysisId,
    analyses,
  } = useCopilot();
  
  // State: Loaded Lists
  const [refModels, setRefModels] = useState<ReferenceModel[]>([]);
  const [selectedRefModelId, setSelectedRefModelId] = useState<string>("");

  // State: Conformance Outcomes
  const [conformanceResult, setConformanceResult] = useState<ConformanceResult | null>(null);
  const [deviations, setDeviations] = useState<Deviation[]>([]);
  const [hotspots, setHotspots] = useState<Hotspot[]>([]);
  const [activityEmissions, setActivityEmissions] = useState<CarbonAttribution[]>([]);
  const [variantEmissions, setVariantEmissions] = useState<VariantEmission[]>([]);
  const [carbonFitnessData, setCarbonFitnessData] = useState<any | null>(null);

  // Pagination & Sorting for Deviations
  const [devLimit] = useState(5);
  const [devOffset, setDevOffset] = useState(0);
  const [devTotal, setDevTotal] = useState(0);
  const [devSortBy, setDevSortBy] = useState("created_at");
  const [devSortOrder, setDevSortOrder] = useState("desc");

  // Filtering for Deviations
  const [devSeverityFilter, setDevSeverityFilter] = useState("");
  const [devActivityFilter, setDevActivityFilter] = useState("");
  const [devStartDate, setDevStartDate] = useState("");
  const [devEndDate, setDevEndDate] = useState("");

  // Pagination & Sorting for Hotspots
  const [hotLimit] = useState(5);
  const [hotOffset, setHotOffset] = useState(0);
  const [hotTotal, setHotTotal] = useState(0);
  const [hotSortBy, setHotSortBy] = useState("emissions");
  const [hotSortOrder, setHotSortOrder] = useState("desc");

  // Filtering for Hotspots
  const [hotSeverityFilter, setHotSeverityFilter] = useState("");
  const [hotActivityFilter, setHotActivityFilter] = useState("");

  // Global States
  const [loading, setLoading] = useState(false);
  const [runningCheck, setRunningCheck] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  // Model Upload Modal
  const [uploadOpen, setUploadOpen] = useState(false);
  const [newModelName, setNewModelName] = useState("");
  const [newModelPnml, setNewModelPnml] = useState("");
  const [newModelBudget, setNewModelBudget] = useState(5000.0);
  const [newModelParentId, setNewModelParentId] = useState("");
  const [uploading, setUploading] = useState(false);

  // Reference Model Builder State
  const [modelSourceTab, setModelSourceTab] = useState<"builder" | "xml">("builder");
  const [builderActivities, setBuilderActivities] = useState<string[]>([
    "Create Purchase Order",
    "Approve Purchase Order",
    "Send To Supplier",
    "Receive Goods",
    "Invoice Processing",
    "Payment Release"
  ]);
  const [selectedStandardActivity, setSelectedStandardActivity] = useState<string>("Create Purchase Order");
  const [customActivityName, setCustomActivityName] = useState<string>("");


  // Clear success message after a delay
  useEffect(() => {
    if (successMessage) {
      const timer = setTimeout(() => setSuccessMessage(null), 4000);
      return () => clearTimeout(timer);
    }
  }, [successMessage]);

  // Load project choice from local storage
  useEffect(() => {
    const lastProj = localStorage.getItem("sustainocpm_conformance_project_id");
    if (lastProj) {
      setSelectedProjectId(lastProj);
    }
  }, []);

  // Fetch Reference Models when workspace/project changes
  useEffect(() => {
    if (activeWorkspace && token) {
      fetchReferenceModels();
    } else {
      setRefModels([]);
      resetOutcomes();
    }
  }, [activeWorkspace, selectedProjectId, token]);

  // Load analysis data when selectedAnalysisId changes
  useEffect(() => {
    if (selectedAnalysisId) {
      loadAnalysisData(selectedAnalysisId);
    } else {
      resetOutcomes();
    }
  }, [selectedAnalysisId]);

  // Refetch deviations when pagination/filters change
  useEffect(() => {
    if (selectedAnalysisId && token) {
      fetchDeviations();
    }
  }, [selectedAnalysisId, devOffset, devSortBy, devSortOrder, devSeverityFilter, devActivityFilter, devStartDate, devEndDate, token]);

  // Refetch hotspots when pagination changes
  useEffect(() => {
    if (selectedAnalysisId && token) {
      fetchHotspots();
    }
  }, [selectedAnalysisId, hotOffset, hotSortBy, hotSortOrder, hotSeverityFilter, hotActivityFilter, token]);

  const resetOutcomes = () => {
    setConformanceResult(null);
    setDeviations([]);
    setHotspots([]);
    setActivityEmissions([]);
    setVariantEmissions([]);
    setCarbonFitnessData(null);
  };



  const fetchReferenceModels = async () => {
    if (!activeWorkspace || !token) return;
    try {
      let url = `${API_URL}/conformance/reference-models?workspace_id=${activeWorkspace.id}`;
      if (selectedProjectId) {
        url += `&project_id=${selectedProjectId}`;
      }
      const res = await fetch(url, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const payload = await res.json();
        if (payload && payload.success) {
          const dataList = Array.isArray(payload.data) ? payload.data : [];
          setRefModels(dataList);
          if (dataList.length > 0 && !selectedRefModelId) {
            setSelectedRefModelId(dataList[0].id);
          }
        } else {
          setRefModels([]);
        }
      }
    } catch (err) {
      console.error("Error loading reference models", err);
    }
  };

  const loadAnalysisData = async (analysisId: string) => {
    if (!analysisId || !token) return;
    setLoading(true);
    setErrorMessage(null);
    resetOutcomes();
    try {
      // 1. Fetch Conformance results
      const confRes = await fetch(`${API_URL}/process/${analysisId}/conformance`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      
      if (confRes.ok) {
        const confPayload = await confRes.json();
        if (confPayload.success && confPayload.data) {
          setConformanceResult(confPayload.data);
          setSelectedRefModelId(confPayload.data.reference_model_id || "");
          
          // 2. Fetch Deviations
          fetchDeviations(analysisId);

          // 3. Fetch Carbon attribution
          fetchCarbonAttribution(analysisId);

          // 4. Fetch Hotspots
          fetchHotspots(analysisId);

          // 5. Fetch Carbon Fitness
          fetchCarbonFitness(analysisId);
        }
      } else {
        // Conformance might not have run yet, which is fine (we show the empty/config state)
        console.log("No conformance run results found for this analysis yet.");
      }
    } catch (err) {
      console.error("Error loading analysis outcomes", err);
      setErrorMessage("Could not retrieve analysis conformance records.");
    } finally {
      setLoading(false);
    }
  };

  const fetchDeviations = async (analysisId: string | null = selectedAnalysisId) => {
    if (!analysisId || !token) return;
    try {
      let url = `${API_URL}/process/${analysisId}/deviations?limit=${devLimit}&offset=${devOffset}&sort_by=${devSortBy}&sort_order=${devSortOrder}`;
      if (devSeverityFilter) url += `&severity=${devSeverityFilter}`;
      if (devActivityFilter) url += `&activity_name=${encodeURIComponent(devActivityFilter)}`;
      if (devStartDate) {
        try {
          const parsedStart = new Date(devStartDate);
          if (!isNaN(parsedStart.getTime())) {
            url += `&start_date=${encodeURIComponent(parsedStart.toISOString())}`;
          }
        } catch (e) {
          console.error("Invalid start date", e);
        }
      }
      if (devEndDate) {
        try {
          const parsedEnd = new Date(devEndDate);
          if (!isNaN(parsedEnd.getTime())) {
            url += `&end_date=${encodeURIComponent(parsedEnd.toISOString())}`;
          }
        } catch (e) {
          console.error("Invalid end date", e);
        }
      }
      
      const res = await fetch(url, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const payload = await res.json();
        if (payload && payload.success) {
          const devList = Array.isArray(payload.data) ? payload.data : [];
          setDeviations(devList);
          setDevTotal(payload.metadata?.total || 0);
        } else {
          setDeviations([]);
          setDevTotal(0);
        }
      }
    } catch (err) {
      console.error("Error loading deviations", err);
    }
  };

  const fetchHotspots = async (analysisId: string | null = selectedAnalysisId) => {
    if (!analysisId || !token) return;
    try {
      let url = `${API_URL}/process/${analysisId}/hotspots?limit=${hotLimit}&offset=${hotOffset}&sort_by=${hotSortBy}&sort_order=${hotSortOrder}`;
      if (hotSeverityFilter) url += `&severity=${hotSeverityFilter}`;
      if (hotActivityFilter) url += `&activity_name=${encodeURIComponent(hotActivityFilter)}`;

      const res = await fetch(url, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const payload = await res.json();
        if (payload && payload.success) {
          const hotList = Array.isArray(payload.data) ? payload.data : [];
          setHotspots(hotList);
          setHotTotal(payload.metadata?.total || 0);
        } else {
          setHotspots([]);
          setHotTotal(0);
        }
      }
    } catch (err) {
      console.error("Error loading hotspots", err);
    }
  };

  const fetchCarbonAttribution = async (analysisId: string | null = selectedAnalysisId) => {
    if (!analysisId || !token) return;
    try {
      const res = await fetch(`${API_URL}/process/${analysisId}/carbon-attribution`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const payload = await res.json();
        if (payload && payload.success && payload.data) {
          const actEmissions = Array.isArray(payload.data.activity_emissions) ? payload.data.activity_emissions : [];
          const varEmissions = Array.isArray(payload.data.variant_emissions) ? payload.data.variant_emissions : [];
          setActivityEmissions(actEmissions);
          setVariantEmissions(varEmissions);
        } else {
          setActivityEmissions([]);
          setVariantEmissions([]);
        }
      }
    } catch (err) {
      console.error("Error loading carbon attribution", err);
    }
  };

  const fetchCarbonFitness = async (analysisId: string | null = selectedAnalysisId) => {
    if (!analysisId || !token) return;
    try {
      const res = await fetch(`${API_URL}/process/${analysisId}/carbon-fitness`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const payload = await res.json();
        if (payload.success && payload.data) {
          setCarbonFitnessData(payload.data);
        }
      }
    } catch (err) {
      console.error("Error loading carbon fitness", err);
    }
  };

  const handleRunConformance = async () => {
    if (!selectedAnalysisId || !selectedRefModelId || !token) {
      setErrorMessage("Select both an analysis run and a reference model to check.");
      return;
    }
    setRunningCheck(true);
    setErrorMessage(null);
    try {
      const res = await fetch(`${API_URL}/process/${selectedAnalysisId}/conformance`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({ reference_model_id: selectedRefModelId })
      });
      const payload = await res.json();
      if (res.ok && payload.success) {
        setSuccessMessage("Conformance check run and carbon attribution calculated successfully!");
        loadAnalysisData(selectedAnalysisId);
      } else {
        const errDesc = payload.errors ? payload.errors[0]?.message : "Replay diagnostics failed";
        setErrorMessage(`Execution Failed: ${errDesc}`);
      }
    } catch (err: any) {
      setErrorMessage(`Network error executing conformance check: ${err.message}`);
    } finally {
      setRunningCheck(false);
    }
  };

  const handleSaveModel = async (runConformanceImmediately: boolean) => {
    if (!newModelName || !activeWorkspace || !selectedProjectId || !token) {
      setErrorMessage("Provide a name and configure all model details.");
      return;
    }
    
    let pnmlContent = "";
    if (modelSourceTab === "builder") {
      if (builderActivities.length === 0) {
        setErrorMessage("Sequence must contain at least one activity.");
        return;
      }
      pnmlContent = compileToPnml(builderActivities);
    } else {
      if (!newModelPnml) {
        setErrorMessage("Provide the PNML XML definition.");
        return;
      }
      pnmlContent = newModelPnml;
    }

    setUploading(true);
    setErrorMessage(null);
    try {
      const modelDef = {
        format: "pnml",
        content: pnmlContent,
        carbon_budget: parseFloat(newModelBudget.toString())
      };
      
      const payloadBody: any = {
        workspace_id: activeWorkspace.id,
        project_id: selectedProjectId,
        model_name: newModelName,
        model_definition: modelDef
      };
      
      if (newModelParentId) {
        payloadBody.parent_model_id = newModelParentId;
      }

      const res = await fetch(`${API_URL}/conformance/reference-models`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify(payloadBody)
      });
      const data = await res.json();
      if (res.ok && data.success) {
        const createdModel = data.data;
        setSuccessMessage(`Reference model '${newModelName}' saved successfully!`);
        setUploadOpen(false);
        setNewModelName("");
        setNewModelPnml("");
        setNewModelBudget(5000.0);
        setNewModelParentId("");
        
        await fetchReferenceModels();
        setSelectedRefModelId(createdModel.id);
        
        if (runConformanceImmediately && selectedAnalysisId) {
          setRunningCheck(true);
          try {
            const confRes = await fetch(`${API_URL}/process/${selectedAnalysisId}/conformance`, {
              method: "POST",
              headers: {
                "Content-Type": "application/json",
                Authorization: `Bearer ${token}`
              },
              body: JSON.stringify({ reference_model_id: createdModel.id })
            });
            const confPayload = await confRes.json();
            if (confRes.ok && confPayload.success) {
              setSuccessMessage("Reference model saved and conformance run successfully!");
              loadAnalysisData(selectedAnalysisId);
            } else {
              const errDesc = confPayload.errors ? confPayload.errors[0]?.message : "Replay diagnostics failed";
              setErrorMessage(`Reference model saved, but conformance execution failed: ${errDesc}`);
            }
          } catch (err: any) {
            setErrorMessage(`Reference model saved, but network error executing conformance check: ${err.message}`);
          } finally {
            setRunningCheck(false);
          }
        }
      } else {
        const desc = data.errors ? data.errors[0]?.message : "Could not save reference model";
        setErrorMessage(`Save Failed: ${desc}`);
      }
    } catch (err: any) {
      setErrorMessage(`Error: ${err.message}`);
    } finally {
      setUploading(false);
    }
  };


  const handleProjectChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const projId = e.target.value;
    setSelectedProjectId(projId || null);
    setSelectedAnalysisId(null);
    resetOutcomes();
    if (projId) {
      localStorage.setItem("sustainocpm_conformance_project_id", projId);
    } else {
      localStorage.removeItem("sustainocpm_conformance_project_id");
    }
  };

  const handleAnalysisChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const analysisId = e.target.value;
    setSelectedAnalysisId(analysisId || null);
    setDevOffset(0);
    setHotOffset(0);
  };

  return (
    <div className="w-full">
      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-3xl font-black text-gray-900 tracking-tight">Conformance & Carbon Intelligence</h1>
          <p className="text-gray-500 font-medium mt-1">Audit process conformance violations and attribute carbon intensity.</p>
        </div>
        <Button variant="primary" className="flex items-center gap-2" onClick={() => setUploadOpen(true)}>
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 4v16m8-8H4" />
          </svg>
          Upload Reference Model
        </Button>
      </div>

      {/* Notification Toast */}
      {successMessage && (
        <div className="mb-4 p-4 bg-green-50 border border-green-200 text-green-800 rounded-md text-sm font-semibold flex items-center justify-between gap-2 animate-fade-in shadow-sm">
          <div className="flex items-center gap-2">
            <svg className="w-5 h-5 text-green-500 shrink-0" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
            </svg>
            <span>{successMessage}</span>
          </div>
          <button onClick={() => setSuccessMessage(null)} className="text-green-500 hover:text-green-800 text-lg font-bold px-1 focus:outline-none">&times;</button>
        </div>
      )}

      {errorMessage && (
        <div className="mb-4 p-4 bg-red-50 border border-red-200 text-red-800 rounded-md text-sm font-semibold flex items-center justify-between gap-2 animate-fade-in shadow-sm">
          <div className="flex items-center gap-2">
            <svg className="w-5 h-5 text-red-500 shrink-0" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
            </svg>
            <span>{errorMessage}</span>
          </div>
          <button onClick={() => setErrorMessage(null)} className="text-red-500 hover:text-red-800 text-lg font-bold px-1 focus:outline-none">&times;</button>
        </div>
      )}

      {/* Configuration Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        
        {/* SECTION 1: Analysis Selector */}
        <Card title="1. Select Analysis" className="lg:col-span-1 h-full">
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-1">Project</label>
              <select
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm bg-white focus:outline-none focus:ring-2 focus:ring-blue-500 text-gray-900"
                value={selectedProjectId || ""}
                onChange={handleProjectChange}
              >
                <option value="">-- All Projects --</option>
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} {p.is_archived ? "(Archived)" : ""}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-1">Process Analysis Run</label>
              <select
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm bg-white focus:outline-none focus:ring-2 focus:ring-blue-500 text-gray-900"
                value={selectedAnalysisId || ""}
                onChange={handleAnalysisChange}
                disabled={analyses.length === 0}
              >
                <option value="">
                  {analyses.length === 0 ? "-- No Runs Found --" : "-- Select Analysis Run --"}
                </option>
                {analyses.map((a) => (
                  <option key={a.id} value={a.id}>
                    Version {a.analysis_version} (Created {new Date(a.created_at).toLocaleDateString()})
                  </option>
                ))}
              </select>
              {analyses.length === 0 && selectedProjectId && (
                <p className="text-xs text-amber-600 mt-1.5 font-medium">
                  Please run process discovery for this project first.
                </p>
              )}
            </div>
          </div>
        </Card>

        {/* SECTION 2: Reference Model Panel */}
        <Card title="2. Reference Model Panel" className="lg:col-span-2 h-full">
          <div className="flex flex-col md:flex-row gap-6">
            <div className="flex-1 space-y-4">
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-1">Normative Reference Model</label>
                <select
                  className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm bg-white focus:outline-none focus:ring-2 focus:ring-blue-500 text-gray-900"
                  value={selectedRefModelId}
                  onChange={(e) => setSelectedRefModelId(e.target.value)}
                  disabled={refModels.length === 0}
                >
                  <option value="">
                    {refModels.length === 0 ? "-- No Reference Models --" : "-- Select Reference Model --"}
                  </option>
                  {refModels.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.model_name} (v{m.version} - {m.status})
                    </option>
                  ))}
                </select>
              </div>

              {selectedRefModelId && (
                <div className="p-3 bg-blue-50 border border-blue-100 rounded-md text-xs text-blue-800 space-y-1">
                  {(() => {
                    const activeModel = refModels.find((m) => m.id === selectedRefModelId);
                    if (!activeModel) return null;
                    return (
                      <>
                        <p className="font-bold text-sm text-blue-900">{activeModel.model_name}</p>
                        <p><span className="font-semibold">Format:</span> {activeModel.model_definition.format.toUpperCase()}</p>
                        <p><span className="font-semibold">Carbon Budget:</span> {activeModel.model_definition.carbon_budget} kg CO2e</p>
                        <p><span className="font-semibold">Version:</span> {activeModel.version}</p>
                        <p><span className="font-semibold">Created At:</span> {new Date(activeModel.created_at).toLocaleString()}</p>
                      </>
                    );
                  })()}
                </div>
              )}
            </div>

            <div className="w-full md:w-56 flex flex-col justify-end">
              <Button
                variant="primary"
                onClick={handleRunConformance}
                disabled={runningCheck || !selectedAnalysisId || !selectedRefModelId}
                className="w-full py-3 h-12 flex items-center justify-center gap-2 shadow-md hover:scale-101 active:scale-99"
              >
                {runningCheck ? (
                  <>
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                    Executing Replay...
                  </>
                ) : (
                  <>
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    Run Conformance Check
                  </>
                )}
              </Button>
            </div>
          </div>
        </Card>
      </div>

      {/* Loading Overlay */}
      {loading ? (
        <div className="py-24 text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="text-gray-500 font-semibold mt-4">Retrieving conformance validation metrics...</p>
        </div>
      ) : conformanceResult ? (
        <div className="space-y-6">
          
          {/* SECTION 3: Conformance Summary Cards */}
          <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
            
            <div className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm hover:shadow-md transition-all">
              <p className="text-xs font-bold text-gray-400 uppercase tracking-wide">Fitness Score</p>
              <p className="text-2xl font-black text-blue-600 mt-1">{(conformanceResult.fitness_score * 100).toFixed(1)}%</p>
              <div className="w-full bg-gray-100 h-1.5 rounded-full mt-3 overflow-hidden">
                <div className="bg-blue-600 h-full" style={{ width: `${conformanceResult.fitness_score * 100}%` }}></div>
              </div>
            </div>

            <div className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm hover:shadow-md transition-all">
              <p className="text-xs font-bold text-gray-400 uppercase tracking-wide">Precision Score</p>
              <p className="text-2xl font-black text-indigo-600 mt-1">{(conformanceResult.precision_score * 100).toFixed(1)}%</p>
              <div className="w-full bg-gray-100 h-1.5 rounded-full mt-3 overflow-hidden">
                <div className="bg-indigo-600 h-full" style={{ width: `${conformanceResult.precision_score * 100}%` }}></div>
              </div>
            </div>

            <div className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm hover:shadow-md transition-all">
              <p className="text-xs font-bold text-gray-400 uppercase tracking-wide">Carbon Fitness</p>
              <p className="text-2xl font-black text-green-600 mt-1">{(conformanceResult.carbon_fitness_score * 100).toFixed(1)}%</p>
              <div className="w-full bg-gray-100 h-1.5 rounded-full mt-3 overflow-hidden">
                <div className="bg-green-600 h-full" style={{ width: `${conformanceResult.carbon_fitness_score * 100}%` }}></div>
              </div>
            </div>

            <div className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm hover:shadow-md transition-all">
              <p className="text-xs font-bold text-gray-400 uppercase tracking-wide">Carbon Budget</p>
              <p className="text-xl font-bold text-gray-900 mt-1">{conformanceResult.carbon_budget.toFixed(1)} kg</p>
              <p className="text-xs text-gray-400 mt-3 font-medium">Specified in reference model</p>
            </div>

            <div className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm hover:shadow-md transition-all">
              <p className="text-xs font-bold text-gray-400 uppercase tracking-wide">Actual Emissions</p>
              <p className="text-xl font-bold text-gray-900 mt-1">{conformanceResult.actual_emissions.toFixed(1)} kg</p>
              <p className="text-xs text-gray-400 mt-3 font-medium">Calculated activity totals</p>
            </div>

            <div className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm hover:shadow-md transition-all">
              <p className="text-xs font-bold text-gray-400 uppercase tracking-wide">Excess Emissions</p>
              <p className={`text-xl font-bold mt-1 ${conformanceResult.budget_exceeded ? "text-red-600" : "text-green-600"}`}>
                {conformanceResult.excess_emissions.toFixed(1)} kg
              </p>
              <span className={`inline-block text-[10px] font-bold px-2 py-0.5 rounded-full mt-2 ${
                conformanceResult.budget_exceeded ? "bg-red-50 border border-red-100 text-red-700" : "bg-green-50 border border-green-100 text-green-700"
              }`}>
                {conformanceResult.budget_exceeded ? "Budget Exceeded" : "Compliant"}
              </span>
            </div>
          </div>

          {/* Deviation and Carbon Panel Split */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            
            {/* SECTION 4: Deviation Explorer */}
            <div className="lg:col-span-8 space-y-6">
              <Card title="4. Deviation Explorer (Token Diagnostics)">
                {/* Filters Row */}
                <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 mb-4">
                  <select
                    className="px-3 py-1.5 border border-gray-300 rounded-md text-xs bg-white text-gray-900"
                    value={devSeverityFilter}
                    onChange={(e) => { setDevSeverityFilter(e.target.value); setDevOffset(0); }}
                  >
                    <option value="">All Severities</option>
                    <option value="Critical">Critical</option>
                    <option value="High">High</option>
                    <option value="Medium">Medium</option>
                    <option value="Low">Low</option>
                  </select>

                  <input
                    type="text"
                    placeholder="Search activity..."
                    className="px-3 py-1.5 border border-gray-300 rounded-md text-xs text-gray-900 placeholder-gray-400 focus:outline-none"
                    value={devActivityFilter}
                    onChange={(e) => { setDevActivityFilter(e.target.value); setDevOffset(0); }}
                  />

                  <input
                    type="date"
                    className="px-3 py-1.5 border border-gray-300 rounded-md text-xs text-gray-900 focus:outline-none"
                    value={devStartDate}
                    onChange={(e) => { setDevStartDate(e.target.value); setDevOffset(0); }}
                    placeholder="Start date"
                  />

                  <input
                    type="date"
                    className="px-3 py-1.5 border border-gray-300 rounded-md text-xs text-gray-900 focus:outline-none"
                    value={devEndDate}
                    onChange={(e) => { setDevEndDate(e.target.value); setDevOffset(0); }}
                    placeholder="End date"
                  />
                </div>

                {/* Table View */}
                {deviations.length === 0 ? (
                  <div className="p-8 text-center bg-gray-50 border-2 border-dashed border-gray-200 rounded-lg">
                    <p className="text-sm font-semibold text-gray-500">No deviations detected</p>
                    <p className="text-xs text-gray-400 mt-1">This process trace run conforms fully to the normative model definition.</p>
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs border-collapse">
                      <thead>
                        <tr className="border-b border-gray-200 bg-gray-50 text-gray-500 uppercase font-bold tracking-wider">
                          <th className="p-3 cursor-pointer select-none hover:bg-gray-100" onClick={() => { setDevSortBy("activity_name"); setDevSortOrder(devSortOrder === "asc" ? "desc" : "asc"); }}>
                            Activity {devSortBy === "activity_name" && (devSortOrder === "asc" ? "↑" : "↓")}
                          </th>
                          <th className="p-3 cursor-pointer select-none hover:bg-gray-100" onClick={() => { setDevSortBy("deviation_type"); setDevSortOrder(devSortOrder === "asc" ? "desc" : "asc"); }}>
                            Deviation Type {devSortBy === "deviation_type" && (devSortOrder === "asc" ? "↑" : "↓")}
                          </th>
                          <th className="p-3 cursor-pointer select-none hover:bg-gray-100" onClick={() => { setDevSortBy("severity"); setDevSortOrder(devSortOrder === "asc" ? "desc" : "asc"); }}>
                            Severity {devSortBy === "severity" && (devSortOrder === "asc" ? "↑" : "↓")}
                          </th>
                          <th className="p-3">Expected</th>
                          <th className="p-3">Actual</th>
                          <th className="p-3">Case ID</th>
                        </tr>
                      </thead>
                      <tbody>
                        {deviations.map((dev) => (
                          <tr key={dev.id} className="border-b border-gray-100 hover:bg-gray-50 transition-all font-medium text-gray-800">
                            <td className="p-3 font-semibold text-gray-900">{dev.activity_name}</td>
                            <td className="p-3 capitalize">{dev.deviation_type.replace("_", " ")}</td>
                            <td className="p-3">
                              <span className={`inline-block text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                                dev.severity === "Critical" ? "bg-red-50 border-red-100 text-red-700" :
                                dev.severity === "High" ? "bg-orange-50 border-orange-100 text-orange-700" :
                                dev.severity === "Medium" ? "bg-amber-50 border-amber-100 text-amber-700" :
                                "bg-green-50 border-green-100 text-green-700"
                              }`}>
                                {dev.severity}
                              </span>
                            </td>
                            <td className="p-3 font-mono text-gray-500">{dev.expected_transition || "—"}</td>
                            <td className="p-3 font-mono text-gray-500">{dev.actual_transition || "—"}</td>
                            <td className="p-3 font-mono text-gray-400">{dev.case_id}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>

                    {/* Pagination Controls */}
                    <div className="flex items-center justify-between mt-4 border-t border-gray-100 pt-4 text-gray-500">
                      <p className="text-xs">
                        Showing <span className="font-bold">{devOffset + 1}</span> to <span className="font-bold">{Math.min(devOffset + devLimit, devTotal)}</span> of <span className="font-bold">{devTotal}</span> deviations
                      </p>
                      <div className="flex gap-2">
                        <Button
                          variant="outline"
                          onClick={() => setDevOffset(Math.max(0, devOffset - devLimit))}
                          disabled={devOffset === 0}
                          className="px-3 py-1 text-xs"
                        >
                          Previous
                        </Button>
                        <Button
                          variant="outline"
                          onClick={() => setDevOffset(devOffset + devLimit)}
                          disabled={devOffset + devLimit >= devTotal}
                          className="px-3 py-1 text-xs"
                        >
                          Next
                        </Button>
                      </div>
                    </div>
                  </div>
                )}
              </Card>

              {/* SECTION 5: Carbon Attribution Panel */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <Card title="5. Activity Emission Attribution">
                  {activityEmissions.length === 0 ? (
                    <p className="text-xs text-gray-400 py-6 text-center">No activity carbon attribution mapped yet.</p>
                  ) : (
                    <div className="space-y-3">
                      {activityEmissions.map((ae) => (
                        <div key={ae.id} className="flex justify-between items-center text-xs p-2 bg-gray-50 rounded-md border border-gray-100 font-medium">
                          <span className="font-bold text-gray-800">{ae.activity_name}</span>
                          <span className="text-gray-900 font-mono font-semibold">{ae.emissions.toFixed(1)} kg CO2e</span>
                        </div>
                      ))}
                    </div>
                  )}
                </Card>

                <Card title="5. Case Variant Carbon Intensity">
                  {variantEmissions.length === 0 ? (
                    <p className="text-xs text-gray-400 py-6 text-center">No variant carbon emissions mapped yet.</p>
                  ) : (
                    <div className="space-y-3">
                      {variantEmissions.map((ve) => (
                        <div key={ve.id} className="p-3 bg-gray-50 border border-gray-100 rounded-lg text-xs space-y-2 font-medium">
                          <div className="flex justify-between items-center">
                            <span className="font-bold text-blue-700">{ve.variant_name}</span>
                            <span className="text-gray-400 font-bold">Freq: {ve.frequency}</span>
                          </div>
                          <div className="flex justify-between items-center text-gray-800">
                            <span>Total Emissions</span>
                            <span className="font-mono font-bold">{ve.total_emissions.toFixed(1)} kg</span>
                          </div>
                          <div className="flex justify-between items-center text-gray-800">
                            <span>Intensity/Execution</span>
                            <span className="font-mono font-bold text-indigo-600">{ve.emissions_per_execution.toFixed(1)} kg</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </Card>
              </div>
            </div>

            {/* Side Column: Hotspots and Carbon Fitness */}
            <div className="lg:col-span-4 space-y-6">
              
              {/* SECTION 6: Emission Hotspots Panel */}
              <Card title="6. Emission Hotspots Panel">
                {hotspots.length === 0 ? (
                  <div className="p-8 text-center bg-gray-50 border-2 border-dashed border-gray-200 rounded-lg">
                    <p className="text-sm font-semibold text-gray-500">No hotspots evaluated</p>
                    <p className="text-xs text-gray-400 mt-1">Please calculate carbon attribution first.</p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {hotspots.map((h) => (
                      <div key={h.id} className="p-3 bg-gray-50 border border-gray-100 rounded-lg space-y-2 font-medium">
                        <div className="flex justify-between items-center text-xs">
                          <span className="font-bold text-gray-900 truncate max-w-[140px]">{h.activity_name}</span>
                          <span className={`inline-block text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                            h.severity === "Critical" ? "bg-red-50 border-red-100 text-red-700" :
                            h.severity === "High" ? "bg-orange-50 border-orange-100 text-orange-700" :
                            h.severity === "Medium" ? "bg-amber-50 border-amber-100 text-amber-700" :
                            "bg-green-50 border-green-100 text-green-700"
                          }`}>
                            {h.severity}
                          </span>
                        </div>
                        <div className="flex justify-between items-center text-xs text-gray-800">
                          <span>Volume</span>
                          <span className="font-mono font-bold">{h.emissions.toFixed(1)} kg</span>
                        </div>
                        <div>
                          <div className="flex justify-between items-center text-[10px] text-gray-500 mb-1">
                            <span>Contribution Percentage</span>
                            <span>{h.contribution_percentage.toFixed(1)}%</span>
                          </div>
                          <div className="w-full bg-gray-200 h-2 rounded-full overflow-hidden">
                            <div className={`h-full rounded-full ${
                              h.severity === "Critical" ? "bg-red-600" :
                              h.severity === "High" ? "bg-orange-500" :
                              h.severity === "Medium" ? "bg-amber-500" :
                              "bg-green-500"
                            }`} style={{ width: `${h.contribution_percentage}%` }}></div>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </Card>

              {/* SECTION 7: Carbon Fitness Panel */}
              <Card title="7. Carbon Fitness Panel">
                {carbonFitnessData ? (
                  <div className="space-y-6 text-center py-4">
                    {/* Ring Visualization */}
                    <div className="relative inline-flex items-center justify-center">
                      <svg className="w-28 h-28 transform -rotate-90">
                        <circle cx="56" cy="56" r="48" strokeWidth="8" stroke="#f3f4f6" fill="transparent" />
                        <circle cx="56" cy="56" r="48" strokeWidth="8"
                          stroke={carbonFitnessData.budget_exceeded ? "#ef4444" : "#22c55e"}
                          fill="transparent"
                          strokeDasharray={301.6}
                          strokeDashoffset={301.6 - (301.6 * carbonFitnessData.carbon_fitness_score)}
                          strokeLinecap="round"
                        />
                      </svg>
                      <div className="absolute text-center">
                        <span className="text-2xl font-black text-gray-900">
                          {(carbonFitnessData.carbon_fitness_score * 100).toFixed(0)}%
                        </span>
                        <p className="text-[10px] font-bold text-gray-400 uppercase tracking-wide">Score</p>
                      </div>
                    </div>

                    <div className="text-left space-y-3 text-xs font-semibold text-gray-700">
                      <div className="flex justify-between items-center border-b border-gray-100 pb-2">
                        <span>Compliance Factor</span>
                        <span className="font-bold text-gray-900">{carbonFitnessData.compliance_factor.toFixed(2)}</span>
                      </div>
                      <div className="flex justify-between items-center border-b border-gray-100 pb-2">
                        <span>Budget Compliance</span>
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${
                          carbonFitnessData.budget_exceeded ? "bg-red-50 border-red-100 text-red-700" : "bg-green-50 border-green-100 text-green-700"
                        }`}>
                          {carbonFitnessData.budget_exceeded ? "Limit Exceeded" : "Compliant"}
                        </span>
                      </div>
                      <div className="flex justify-between items-center border-b border-gray-100 pb-2">
                        <span>Excess Emissions</span>
                        <span className={`font-mono font-bold ${carbonFitnessData.budget_exceeded ? "text-red-600" : "text-green-600"}`}>
                          {carbonFitnessData.excess_emissions.toFixed(1)} kg CO2e
                        </span>
                      </div>
                    </div>

                    <div className="p-3 bg-gray-50 border border-gray-100 rounded-md text-[10px] text-gray-500 font-medium text-left italic">
                      Formula: {carbonFitnessData.formula}
                    </div>
                  </div>
                ) : (
                  <p className="text-xs text-gray-400 py-6 text-center">No carbon fitness scores evaluated yet.</p>
                )}
              </Card>

            </div>

          </div>

        </div>
      ) : (
        /* Empty State */
        <div className="bg-white border border-gray-200 rounded-xl p-16 text-center max-w-2xl mx-auto shadow-sm">
          <div className="w-16 h-16 bg-blue-50 border border-blue-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <svg className="w-8 h-8 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </div>
          <h3 className="text-lg font-black text-gray-900">No Conformance Analytics Loaded</h3>
          <p className="text-sm text-gray-500 font-medium mt-2 max-w-md mx-auto">
            Select a project and process analysis run on the panels above. If a check has already been performed, it will load dynamically. Otherwise, select a reference model and trigger a check run.
          </p>
        </div>
      )}

      {/* Upload/Builder Reference Model Modal */}
      <Modal isOpen={uploadOpen} onClose={() => setUploadOpen(false)} title="Reference Model Builder & Uploader">
        <div className="space-y-4">
          {/* Tab Selection */}
          <div className="flex border-b border-gray-200 mb-2">
            <button
              type="button"
              className={`flex-1 pb-2 text-center text-sm font-bold border-b-2 transition-all ${
                modelSourceTab === "builder"
                  ? "border-blue-500 text-blue-600 font-extrabold"
                  : "border-transparent text-gray-500 hover:text-gray-700"
              }`}
              onClick={() => setModelSourceTab("builder")}
            >
              Visual Model Builder
            </button>
            <button
              type="button"
              className={`flex-1 pb-2 text-center text-sm font-bold border-b-2 transition-all ${
                modelSourceTab === "xml"
                  ? "border-blue-500 text-blue-600 font-extrabold"
                  : "border-transparent text-gray-500 hover:text-gray-700"
              }`}
              onClick={() => setModelSourceTab("xml")}
            >
              Upload Raw PNML
            </button>
          </div>

          <Input
            label="Model Name"
            placeholder="e.g. Normative Order-to-Cash Model"
            value={newModelName}
            onChange={(e) => setNewModelName(e.target.value)}
            required
            disabled={uploading}
          />

          {modelSourceTab === "builder" ? (
            <>
              {/* Visual Sequence Flow Diagram */}
              <div className="bg-gray-50 border border-gray-200 rounded-lg p-3 mb-2">
                <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wide mb-1.5">Normative Process Flow Preview</label>
                <div className="flex flex-wrap items-center gap-1.5 text-[11px] font-semibold text-gray-800">
                  <span className="bg-blue-100 text-blue-800 px-1.5 py-0.5 rounded font-bold shadow-xs">Start</span>
                  {builderActivities.length === 0 ? (
                    <>
                      <span className="text-gray-400">→</span>
                      <span className="text-gray-400 italic font-normal">Empty Sequence</span>
                    </>
                  ) : (
                    builderActivities.map((act, index) => (
                      <React.Fragment key={index}>
                        <span className="text-gray-400 text-xs">→</span>
                        <span className="bg-white border border-gray-200 text-gray-900 px-2 py-1 rounded shadow-xs flex items-center gap-1 hover:border-blue-300 transition-colors">
                          <span className="bg-gray-100 text-gray-500 text-[9px] w-3.5 h-3.5 rounded-full flex items-center justify-center font-bold">{index + 1}</span>
                          {act}
                        </span>
                      </React.Fragment>
                    ))
                  )}
                  <span className="text-gray-400 text-xs">→</span>
                  <span className="bg-indigo-100 text-indigo-800 px-1.5 py-0.5 rounded font-bold shadow-xs">End</span>
                </div>
              </div>

              {/* Sequence Editor */}
              <div className="border border-gray-200 rounded-lg p-3 space-y-2.5 mb-2 bg-white">
                <div className="flex justify-between items-center border-b border-gray-100 pb-1.5">
                  <h4 className="text-xs font-bold text-gray-800">Configure Activities Sequence</h4>
                  <span className="text-[10px] text-gray-500 font-bold bg-gray-100 px-1.5 py-0.5 rounded-full">{builderActivities.length} steps</span>
                </div>
                
                {/* List of current activities */}
                <div className="max-h-40 overflow-y-auto space-y-1.5 pr-1">
                  {builderActivities.map((act, idx) => (
                    <div key={idx} className="flex justify-between items-center p-1.5 bg-gray-50 border border-gray-200 rounded text-[11px] font-medium text-gray-800">
                      <div className="flex items-center gap-1.5">
                        <span className="bg-gray-200 text-gray-600 text-[9px] w-3.5 h-3.5 rounded-full flex items-center justify-center font-bold">{idx + 1}</span>
                        <span className="truncate max-w-[220px]">{act}</span>
                      </div>
                      <div className="flex items-center gap-1">
                        <button
                          type="button"
                          disabled={idx === 0}
                          onClick={() => {
                            const nextList = [...builderActivities];
                            const temp = nextList[idx];
                            nextList[idx] = nextList[idx - 1];
                            nextList[idx - 1] = temp;
                            setBuilderActivities(nextList);
                          }}
                          className="p-0.5 hover:bg-gray-200 text-gray-500 rounded disabled:opacity-30 disabled:hover:bg-transparent"
                          title="Move Up"
                        >
                          <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2.5" d="M5 15l7-7 7 7" />
                          </svg>
                        </button>
                        <button
                          type="button"
                          disabled={idx === builderActivities.length - 1}
                          onClick={() => {
                            const nextList = [...builderActivities];
                            const temp = nextList[idx];
                            nextList[idx] = nextList[idx + 1];
                            nextList[idx + 1] = temp;
                            setBuilderActivities(nextList);
                          }}
                          className="p-0.5 hover:bg-gray-200 text-gray-500 rounded disabled:opacity-30 disabled:hover:bg-transparent"
                          title="Move Down"
                        >
                          <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2.5" d="M19 9l-7 7-7-7" />
                          </svg>
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setBuilderActivities(builderActivities.filter((_, i) => i !== idx));
                          }}
                          className="p-0.5 hover:bg-red-50 text-red-500 rounded"
                          title="Delete Step"
                        >
                          <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                          </svg>
                        </button>
                      </div>
                    </div>
                  ))}
                  {builderActivities.length === 0 && (
                    <p className="text-[11px] text-gray-400 italic text-center py-3">No activities configured. Add steps below to build your model.</p>
                  )}
                </div>

                {/* Controls to add a new activity */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-2 pt-2 border-t border-gray-100">
                  <div className="md:col-span-2 flex flex-col gap-1.5">
                    <select
                      value={selectedStandardActivity}
                      onChange={(e) => setSelectedStandardActivity(e.target.value)}
                      className="w-full px-2.5 py-1 border border-gray-300 rounded text-[11px] bg-white text-gray-900"
                    >
                      <option value="">-- Or Choose Custom Activity --</option>
                      {STANDARD_ACTIVITIES.map((act) => (
                        <option key={act} value={act}>{act}</option>
                      ))}
                    </select>
                    <input
                      type="text"
                      placeholder="Or enter custom activity name..."
                      value={customActivityName}
                      onChange={(e) => {
                        setCustomActivityName(e.target.value);
                        if (e.target.value) {
                          setSelectedStandardActivity("");
                        }
                      }}
                      className="w-full px-2.5 py-1 border border-gray-300 rounded text-[11px] text-gray-900 placeholder-gray-400"
                    />
                  </div>
                  <div className="flex items-end">
                    <button
                      type="button"
                      onClick={() => {
                        const toAdd = customActivityName.trim() || selectedStandardActivity;
                        if (toAdd) {
                          setBuilderActivities([...builderActivities, toAdd]);
                          setCustomActivityName("");
                          setSelectedStandardActivity("Create Purchase Order");
                        }
                      }}
                      className="w-full h-8 bg-gray-100 hover:bg-gray-200 border border-gray-300 text-gray-700 text-[11px] font-bold rounded flex items-center justify-center gap-1"
                    >
                      <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2.5" d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
                      </svg>
                      Add Step
                    </button>
                  </div>
                </div>
              </div>
            </>
          ) : (
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-1">PNML Definition (XML)</label>
              <textarea
                placeholder="Paste PNML XML content here..."
                rows={8}
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-xs font-mono text-gray-900 bg-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
                value={newModelPnml}
                onChange={(e) => setNewModelPnml(e.target.value)}
                required
                disabled={uploading}
              />
            </div>
          )}

          <Input
            label="Carbon Budget Target (kg CO2e)"
            type="number"
            step="0.1"
            value={newModelBudget}
            onChange={(e) => setNewModelBudget(parseFloat(e.target.value))}
            required
            disabled={uploading}
          />

          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">Parent Reference Model (Optional Lineage)</label>
            <select
              className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm bg-white focus:outline-none focus:ring-2 focus:ring-blue-500 text-gray-900"
              value={newModelParentId}
              onChange={(e) => setNewModelParentId(e.target.value)}
              disabled={uploading || refModels.length === 0}
            >
              <option value="">-- No Parent (v1 Initial Model) --</option>
              {refModels.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.model_name} (v{m.version})
                </option>
              ))}
            </select>
            <p className="text-[10px] text-gray-400 mt-1 font-medium">
              Selecting a parent will link this model version in the database version lineage tree.
            </p>
          </div>

          <div className="flex justify-end gap-2.5 border-t border-gray-100 pt-4 mt-6">
            <Button variant="outline" type="button" onClick={() => setUploadOpen(false)} disabled={uploading}>
              Cancel
            </Button>
            <Button
              variant="outline"
              type="button"
              onClick={() => handleSaveModel(false)}
              disabled={uploading}
              className="flex items-center gap-1.5"
            >
              Save Model
            </Button>
            <Button
              variant="primary"
              type="button"
              onClick={() => handleSaveModel(true)}
              disabled={uploading}
              className="flex items-center gap-1.5 shadow-md"
            >
              {uploading ? (
                <>
                  <div className="animate-spin rounded-full h-3.5 w-3.5 border-b-2 border-white"></div>
                  Saving...
                </>
              ) : (
                "Save & Run Conformance"
              )}
            </Button>
          </div>
        </div>
      </Modal>

    </div>
  );
}
