import uuid
import json
import hashlib
from datetime import datetime, timezone
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.models import (
    ProcessAnalysis,
    ScenarioSimulation,
    ScenarioType
)
from app.services.ocel_service import OcelGenerationService

class ObjectConformanceService:
    # Bug 3 fix: "Approve PO" was missing, causing it to register as an Unexpected Activity
    # deviation on every trace, skewing object-level fitness. Full 4-step lifecycle added.
    EXPECTED_LIFECYCLES = {
        "PurchaseOrder": ["Create PO", "Approve PO", "Dispatch", "Deliver"],
        "Supplier":      ["Create PO", "Approve PO", "Dispatch", "Deliver"],
        "Shipment":      ["Create PO", "Approve PO", "Dispatch", "Deliver"],
        "Invoice":       ["Create PO", "Approve PO", "Dispatch", "Deliver"],
        "Material":      ["Create PO", "Approve PO", "Dispatch", "Deliver"],
        "Transport":     ["Create PO", "Approve PO", "Dispatch", "Deliver"],
        "Case":          ["Create PO", "Approve PO", "Dispatch", "Deliver"]
    }

    def __init__(self, db: Session):
        self.db = db

    def _lcs(self, x: List[str], y: List[str]) -> int:
        m, n = len(x), len(y)
        dp = [[0] * (n + 1) for _ in range(m + 1)]
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if x[i - 1] == y[j - 1]:
                    dp[i][j] = dp[i - 1][j - 1] + 1
                else:
                    dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
        return dp[m][n]

    def _calculate_fitness_and_deviations(self, object_id: str, object_type: str, actual_lifecycle: List[str]) -> tuple:
        expected = self.EXPECTED_LIFECYCLES.get(object_type, [])
        if not expected:
            return 1.0, [], "Low"

        # Calculate LCS fitness
        lcs_len = self._lcs(expected, actual_lifecycle)
        fitness = lcs_len / max(1, len(expected), len(actual_lifecycle))

        deviations = []
        # 1. Missing Activities
        for act in expected:
            if act not in actual_lifecycle:
                deviations.append({
                    "object_id": object_id,
                    "deviation_type": "Missing Activity",
                    "expected": act,
                    "actual": None
                })

        # 2. Unexpected Activities
        for act in actual_lifecycle:
            if act not in expected:
                deviations.append({
                    "object_id": object_id,
                    "deviation_type": "Unexpected Activity",
                    "expected": None,
                    "actual": act
                })

        # 3. Ordering Violations
        filtered_actual = [act for act in actual_lifecycle if act in expected]
        ordering_violation = False
        for i in range(len(filtered_actual)):
            for j in range(i + 1, len(filtered_actual)):
                idx_i = expected.index(filtered_actual[i])
                idx_j = expected.index(filtered_actual[j])
                if idx_i > idx_j:
                    ordering_violation = True
                    break
            if ordering_violation:
                break

        if ordering_violation:
            deviations.append({
                "object_id": object_id,
                "deviation_type": "Ordering Violation",
                "expected": f"Sequence matching: {', '.join(expected)}",
                "actual": f"Sequence matching: {', '.join(actual_lifecycle)}"
            })

        # Classification
        if fitness < 0.60:
            severity = "Critical"
        elif fitness < 0.75:
            severity = "High"
        elif fitness < 0.90:
            severity = "Medium"
        else:
            severity = "Low"

        return fitness, deviations, severity

    def generate_and_persist(self, analysis_id: uuid.UUID) -> Dict[str, Any]:
        analysis = self.db.query(ProcessAnalysis).filter(
            ProcessAnalysis.id == analysis_id,
            ProcessAnalysis.is_deleted == False
        ).first()
        if not analysis:
            raise ValueError("Analysis not found")

        # Load latest OCEL Snapshot
        ocel_service = OcelGenerationService(self.db)
        latest_ocel = ocel_service.get_latest(analysis_id)
        ocel_data = latest_ocel.get("ocel", {})
        # Sprint 3D.1: OCEL 1.0 PM4Py dict-keyed format
        raw_objects = ocel_data.get("ocel:objects") or ocel_data.get("objects") or {}
        if isinstance(raw_objects, dict):
            ocel_objects = [
                dict(obj, object_id=obj_id, object_type=obj.get("ocel:type", obj.get("object_type", "")))
                for obj_id, obj in raw_objects.items()
            ]
        else:
            ocel_objects = list(raw_objects)

        # Sprint 3D.1: extract event IDs for compat metadata
        raw_events = ocel_data.get("ocel:events") or ocel_data.get("events") or {}
        if isinstance(raw_events, dict):
            event_ids_for_compat = list(raw_events.keys())
        else:
            event_ids_for_compat = [e["event_id"] for e in raw_events]

        # Calculate conformance per object
        results = []
        all_deviations = []
        type_groups = {}

        for obj in ocel_objects:
            obj_id = obj.get("object_id")
            obj_type = obj.get("object_type") or obj.get("ocel:type", "")
            lifecycle = obj.get("lifecycle", [])

            fitness, deviations, severity = self._calculate_fitness_and_deviations(obj_id, obj_type, lifecycle)
            all_deviations.extend(deviations)

            res_entry = {
                "object_id": obj_id,
                "object_type": obj_type,
                "fitness_score": round(fitness, 2),
                "severity": severity,
                "deviation_count": len(deviations),
                "lifecycle_length": len(lifecycle)
            }
            results.append(res_entry)

            # Accumulate type aggregates
            if obj_type not in type_groups:
                type_groups[obj_type] = {"total_fitness": 0.0, "count": 0, "critical_count": 0}
            type_groups[obj_type]["total_fitness"] += fitness
            type_groups[obj_type]["count"] += 1
            if severity == "Critical":
                type_groups[obj_type]["critical_count"] += 1

        # Calculate object_type_summary aggregates
        object_type_summary = {}
        for o_type, data in type_groups.items():
            object_type_summary[o_type] = {
                "count": data["count"],
                "average_fitness": round(data["total_fitness"] / data["count"], 2),
                "critical_count": data["critical_count"]
            }

        # Select worst performing object type
        worst_type = None
        worst_type_name = None
        for o_type, summary in object_type_summary.items():
            if worst_type is None:
                worst_type = summary
                worst_type_name = o_type
            else:
                # Compare
                if (summary["average_fitness"] < worst_type["average_fitness"]) or \
                   (summary["average_fitness"] == worst_type["average_fitness"] and summary["critical_count"] > worst_type["critical_count"]) or \
                   (summary["average_fitness"] == worst_type["average_fitness"] and summary["critical_count"] == worst_type["critical_count"] and o_type < worst_type_name):
                    worst_type = summary
                    worst_type_name = o_type

        worst_object_type_block = {
            "object_type": worst_type_name,
            "average_fitness": worst_type["average_fitness"] if worst_type else 0.0,
            "critical_count": worst_type["critical_count"] if worst_type else 0
        } if worst_type_name else {}

        # Get next version
        max_version = self.db.query(
            func.max(func.json_extract(ScenarioSimulation.simulation_metadata, '$.object_conformance_version'))
        ).filter(
            ScenarioSimulation.analysis_id == analysis_id,
            ScenarioSimulation.scenario_type == ScenarioType.PROCESS_EFFICIENCY.value,
            func.json_extract(ScenarioSimulation.simulation_metadata, '$.simulation_type') == 'object_conformance',
            ScenarioSimulation.is_deleted == False
        ).scalar()
        next_version = int(max_version) + 1 if max_version is not None else 1

        # Calculate counts
        critical_objects = sum(1 for r in results if r["severity"] == "Critical")
        high_objects = sum(1 for r in results if r["severity"] == "High")
        medium_objects = sum(1 for r in results if r["severity"] == "Medium")
        low_objects = sum(1 for r in results if r["severity"] == "Low")
        avg_fitness = round(sum(r["fitness_score"] for r in results) / len(results), 2) if results else 1.0

        run_id = str(uuid.uuid4())
        generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        # Future compatibility metadata
        compat = {
            "ocel_ready": True,
            "source_object_ids": [o["object_id"] for o in ocel_objects],
            "source_event_ids": event_ids_for_compat,
            "object_type_summary": object_type_summary
        }

        # Snapshot Metadata Contract
        sim_meta = {
            "simulation_type": "object_conformance",
            "object_conformance_version": next_version,
            "object_conformance_run_id": run_id,
            "object_count": len(results),
            "average_fitness": avg_fitness,
            "critical_objects": critical_objects,
            "high_objects": high_objects,
            "medium_objects": medium_objects,
            "low_objects": low_objects,
            "object_type_summary": object_type_summary,
            "worst_object_type": worst_object_type_block,
            "objects": results,
            "deviations": all_deviations,
            **compat
        }

        payload_str = json.dumps(sim_meta, sort_keys=True)
        sim_meta["snapshot_hash"] = hashlib.sha256(payload_str.encode("utf-8")).hexdigest()
        sim_meta["snapshot_timestamp"] = generated_at

        sim = ScenarioSimulation(
            tenant_id=analysis.tenant_id,
            workspace_id=analysis.workspace_id,
            project_id=analysis.project_id,
            analysis_id=analysis_id,
            scenario_name=f"Object Conformance v{next_version}",
            scenario_description="Generated Object-Centric Conformance Analysis.",
            input_parameters={},
            baseline_emissions=0.0,
            simulated_emissions=0.0,
            emission_reduction=0.0,
            reduction_percentage=0.0,
            scenario_type=ScenarioType.PROCESS_EFFICIENCY.value,
            simulation_confidence_score=100.0,
            simulation_metadata=sim_meta
        )
        self.db.add(sim)
        self.db.commit()

        mapped = sim_meta.copy()
        mapped["conformance_id"] = str(sim.id)
        return mapped

    def get_latest(self, analysis_id: uuid.UUID) -> Dict[str, Any]:
        max_version = self.db.query(
            func.max(func.json_extract(ScenarioSimulation.simulation_metadata, '$.object_conformance_version'))
        ).filter(
            ScenarioSimulation.analysis_id == analysis_id,
            ScenarioSimulation.scenario_type == ScenarioType.PROCESS_EFFICIENCY.value,
            func.json_extract(ScenarioSimulation.simulation_metadata, '$.simulation_type') == 'object_conformance',
            ScenarioSimulation.is_deleted == False
        ).scalar()

        if max_version is None:
            return self.generate_and_persist(analysis_id)

        sim = self.db.query(ScenarioSimulation).filter(
            ScenarioSimulation.analysis_id == analysis_id,
            ScenarioSimulation.scenario_type == ScenarioType.PROCESS_EFFICIENCY.value,
            func.json_extract(ScenarioSimulation.simulation_metadata, '$.simulation_type') == 'object_conformance',
            func.json_extract(ScenarioSimulation.simulation_metadata, '$.object_conformance_version') == max_version,
            ScenarioSimulation.is_deleted == False
        ).first()

        mapped = sim.simulation_metadata.copy()
        mapped["conformance_id"] = str(sim.id)
        return mapped

    def get_worst_object(self, analysis_id: uuid.UUID) -> Dict[str, Any]:
        latest = self.get_latest(analysis_id)
        objects = latest.get("objects", [])
        if not objects:
            return {}
        sorted_objs = sorted(
            objects,
            key=lambda o: (o.get("fitness_score", 1.0), -o.get("deviation_count", 0), o.get("object_id", ""))
        )
        return sorted_objs[0]

    def get_summary(self, analysis_id: uuid.UUID) -> Dict[str, Any]:
        latest = self.get_latest(analysis_id)
        return {
            "object_count": latest.get("object_count", 0),
            "average_fitness": latest.get("average_fitness", 0.0),
            "critical_objects": latest.get("critical_objects", 0),
            "high_objects": latest.get("high_objects", 0),
            "medium_objects": latest.get("medium_objects", 0),
            "low_objects": latest.get("low_objects", 0),
            "object_type_summary": latest.get("object_type_summary", {}),
            "worst_object_type": latest.get("worst_object_type", {}),
            "snapshot_hash": latest.get("snapshot_hash", ""),
            "snapshot_timestamp": latest.get("snapshot_timestamp", "")
        }

    def get_objects(self, analysis_id: uuid.UUID) -> List[Dict[str, Any]]:
        latest = self.get_latest(analysis_id)
        return latest.get("objects", [])

    def get_deviations(self, analysis_id: uuid.UUID) -> List[Dict[str, Any]]:
        latest = self.get_latest(analysis_id)
        return latest.get("deviations", [])

    def get_history(self, analysis_id: uuid.UUID) -> List[Dict[str, Any]]:
        sims = self.db.query(ScenarioSimulation).filter(
            ScenarioSimulation.analysis_id == analysis_id,
            ScenarioSimulation.scenario_type == ScenarioType.PROCESS_EFFICIENCY.value,
            func.json_extract(ScenarioSimulation.simulation_metadata, '$.simulation_type') == 'object_conformance',
            ScenarioSimulation.is_deleted == False
        ).order_by(
            func.json_extract(ScenarioSimulation.simulation_metadata, '$.object_conformance_version').desc()
        ).all()

        return [s.simulation_metadata for s in sims]

    def get_version(self, analysis_id: uuid.UUID, version: int) -> Dict[str, Any]:
        sim = self.db.query(ScenarioSimulation).filter(
            ScenarioSimulation.analysis_id == analysis_id,
            ScenarioSimulation.scenario_type == ScenarioType.PROCESS_EFFICIENCY.value,
            func.json_extract(ScenarioSimulation.simulation_metadata, '$.simulation_type') == 'object_conformance',
            func.json_extract(ScenarioSimulation.simulation_metadata, '$.object_conformance_version') == version,
            ScenarioSimulation.is_deleted == False
        ).first()

        if not sim:
            raise FileNotFoundError("Version not found")

        mapped = sim.simulation_metadata.copy()
        mapped["conformance_id"] = str(sim.id)
        return mapped
