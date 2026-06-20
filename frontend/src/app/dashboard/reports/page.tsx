"use client";

import React, { useState, useEffect } from "react";
import { useAuth } from "../../../context/AuthContext";
import { useCopilot } from "../../../context/CopilotContext";
import { FileText, Download, FileJson, FileSpreadsheet } from "lucide-react";

export default function ReportsPage() {
  const { activeWorkspace } = useAuth();
  const { selectedAnalysisId } = useCopilot();

  const [selectedReport, setSelectedReport] = useState<string>("executive");
  const [reportData, setReportData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const reportTypes = [
    { id: "executive", name: "Executive Report" },
    { id: "sustainability-conformance", name: "Sustainability Conformance" },
    { id: "carbon-intelligence", name: "Carbon Intelligence" },
    { id: "digital-twin", name: "Digital Twin Strategy" }
  ];

  useEffect(() => {
    if (!selectedAnalysisId) return;

    const fetchReport = async () => {
      setLoading(true);
      setError(null);
      try {
        const token = localStorage.getItem("token");
        const res = await fetch(`/api/v1/reports/${selectedReport}/${selectedAnalysisId}`, {
          headers: {
            "Authorization": `Bearer ${token}`
          }
        });

        if (!res.ok) {
          throw new Error("Failed to fetch report data");
        }

        const data = await res.json();
        setReportData(data);
      } catch (err: any) {
        setError(err.message || "An error occurred");
        setReportData(null);
      } finally {
        setLoading(false);
      }
    };

    fetchReport();
  }, [selectedAnalysisId, selectedReport]);

  const downloadJSON = () => {
    if (!reportData) return;
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(reportData, null, 2));
    const dlAnchorElem = document.createElement('a');
    dlAnchorElem.setAttribute("href", dataStr);
    dlAnchorElem.setAttribute("download", `${selectedReport}_report.json`);
    dlAnchorElem.click();
  };

  const downloadFormat = async (format: string) => {
    if (!reportData) return;
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`/api/v1/reports/${selectedReport}/${selectedAnalysisId}?format=${format}`, {
        headers: {
          "Authorization": `Bearer ${token}`
        }
      });
      if (!res.ok) throw new Error(`Failed to download ${format}`);
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${selectedReport}_report.${format === "excel" ? "csv" : format}`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err: any) {
      alert(err.message);
    }
  };

  if (!activeWorkspace || !selectedAnalysisId) {
    return (
      <div className="flex items-center justify-center h-64 text-gray-400">
        Please select a workspace and active analysis.
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      <div className="flex justify-between items-center mb-6">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Reporting Engine</h1>
          <p className="text-sm text-gray-400 mt-1">Generate and export verified system reports.</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        {/* Report Selector */}
        <div className="md:col-span-1 space-y-2">
          <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">Report Type</h2>
          {reportTypes.map(rt => (
            <button
              key={rt.id}
              onClick={() => setSelectedReport(rt.id)}
              className={`w-full text-left px-4 py-3 rounded-lg flex items-center gap-3 transition-colors ${
                selectedReport === rt.id 
                  ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20" 
                  : "bg-slate-800 text-gray-300 border border-slate-700 hover:bg-slate-700"
              }`}
            >
              <FileText className="w-4 h-4" />
              {rt.name}
            </button>
          ))}
        </div>

        {/* Preview Pane */}
        <div className="md:col-span-3 bg-slate-800 border border-slate-700 rounded-xl p-6 flex flex-col h-[600px]">
          <div className="flex justify-between items-center mb-4 pb-4 border-b border-slate-700">
            <h2 className="text-lg font-semibold text-white">Preview Payload</h2>
            <div className="flex items-center gap-2">
              <button 
                onClick={downloadJSON}
                disabled={!reportData}
                className="flex items-center gap-2 px-3 py-1.5 text-xs font-medium text-white bg-slate-700 rounded-md hover:bg-slate-600 disabled:opacity-50"
              >
                <FileJson className="w-3 h-3" /> JSON
              </button>
              <button 
                onClick={() => downloadFormat("pdf")}
                disabled={!reportData}
                className="flex items-center gap-2 px-3 py-1.5 text-xs font-medium text-white bg-slate-700 rounded-md hover:bg-slate-600 disabled:opacity-50"
              >
                <Download className="w-3 h-3" /> PDF
              </button>
              <button 
                onClick={() => downloadFormat("excel")}
                disabled={!reportData}
                className="flex items-center gap-2 px-3 py-1.5 text-xs font-medium text-white bg-slate-700 rounded-md hover:bg-slate-600 disabled:opacity-50"
              >
                <FileSpreadsheet className="w-3 h-3" /> Excel
              </button>
            </div>
          </div>

          <div className="flex-1 overflow-auto bg-[#0d1117] p-4 rounded-lg font-mono text-sm text-gray-300">
            {loading ? (
              <div className="flex items-center justify-center h-full text-emerald-400">Loading report...</div>
            ) : error ? (
              <div className="flex items-center justify-center h-full text-red-400">{error}</div>
            ) : reportData ? (
              <pre>{JSON.stringify(reportData, null, 2)}</pre>
            ) : (
              <div className="flex items-center justify-center h-full text-gray-500">No data available.</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
