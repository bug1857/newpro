import json
import os
from typing import Dict, Any, List

class ReportPayloadValidationError(Exception):
    def __init__(self, errors: List[str]):
        self.errors = errors
        super().__init__("; ".join(errors))

class ReportPayloadService:
    @staticmethod
    def load_report(report_id: str, reports_dir: str) -> Dict[str, Any]:
        report_file = os.path.join(reports_dir, f"brsr_{report_id}.json")
        if not os.path.exists(report_file):
            raise FileNotFoundError(f"Report JSON file not found: {report_file}")
        with open(report_file, "r") as f:
            return json.load(f)

    @staticmethod
    def validate_export_readiness(report: Dict[str, Any]) -> None:
        errors = []
        
        # Check Section A
        sec_a = report.get("section_a")
        if not sec_a or not isinstance(sec_a, dict):
            errors.append("Section A (General Disclosures) is missing or invalid")
        else:
            if not sec_a.get("organization_name") or not sec_a.get("workspace_name"):
                errors.append("Section A is incomplete: organization or workspace name missing")

        # Check Section B
        sec_b = report.get("section_b")
        if not sec_b or not isinstance(sec_b, dict):
            errors.append("Section B (Management and Process Disclosures) is missing or invalid")
        else:
            if sec_b.get("compliance_score") is None:
                errors.append("Section B is incomplete: compliance_score missing")

        # Check Section C
        sec_c = report.get("section_c")
        if not sec_c or not isinstance(sec_c, dict):
            errors.append("Section C (Principle-wise Performance Disclosures) is missing or invalid")
        else:
            if sec_c.get("total_actual_emissions_kg") is None and sec_c.get("total_actual_emissions") is None:
                errors.append("Section C is incomplete: total emissions metric missing")

        # Check Section D
        sec_d = report.get("section_d")
        if not sec_d or not isinstance(sec_d, dict):
            errors.append("Section D (Traceability Matrix) is missing or invalid")
        else:
            if not sec_d.get("traceability_matrix") or len(sec_d.get("traceability_matrix", [])) == 0:
                errors.append("Section D is incomplete: traceability matrix is empty")

        # Check Recommendations
        recs = report.get("recommendations")
        if not recs or not isinstance(recs, list) or len(recs) == 0:
            errors.append("Recommendations are missing: report has no recommendation entries")

        if errors:
            raise ReportPayloadValidationError(errors)

    @staticmethod
    def normalize_report(report: Dict[str, Any]) -> Dict[str, Any]:
        """Ensures consistent metric names and fallback values across exports."""
        normalized = dict(report)
        
        # Normalize Section B fields
        sec_b = normalized.get("section_b", {})
        if "compliance_score" not in sec_b:
            sec_b["compliance_score"] = 0.0
        if "carbon_fitness" not in sec_b:
            sec_b["carbon_fitness"] = 0.0
        if "actual_emissions" not in sec_b:
            sec_b["actual_emissions"] = 0.0
        if "conformance_method" not in sec_b:
            sec_b["conformance_method"] = "Token-Based Replay (TBR)"
        if "deviations_count" not in sec_b:
            sec_b["deviations_count"] = 0
        if "deviations" not in sec_b:
            sec_b["deviations"] = []
        if "bottlenecks" not in sec_b:
            sec_b["bottlenecks"] = []
            
        # Normalize Section C fields
        sec_c = normalized.get("section_c", {})
        if "esg_overall_score" not in sec_c:
            sec_c["esg_overall_score"] = 0.0
        if "total_actual_emissions_kg" not in sec_c:
            sec_c["total_actual_emissions_kg"] = sec_c.get("total_actual_emissions", 0.0)
        if "total_energy_consumption_kwh" not in sec_c:
            sec_c["total_energy_consumption_kwh"] = sec_c.get("energy_kwh", 0.0)
        if "total_water_consumption_liters" not in sec_c:
            sec_c["total_water_consumption_liters"] = sec_c.get("water_consumption", 0.0)
        if "total_waste_generation_kg" not in sec_c:
            sec_c["total_waste_generation_kg"] = sec_c.get("waste_generated", 0.0)
        if "supplier_risk_rankings" not in sec_c:
            sec_c["supplier_risk_rankings"] = sec_c.get("supplier_esg_risk_rankings", [])
        if "carbon_hotspots" not in sec_c:
            sec_c["carbon_hotspots"] = []
            
        # Normalize Section D
        sec_d = normalized.get("section_d", {})
        if "traceability_matrix" not in sec_d:
            sec_d["traceability_matrix"] = []

        normalized["section_b"] = sec_b
        normalized["section_c"] = sec_c
        normalized["section_d"] = sec_d
        
        return normalized
