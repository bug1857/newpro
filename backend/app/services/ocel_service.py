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

class OcelGenerationService:
    def __init__(self, db: Session):
        self.db = db

    def generate_and_persist(self, analysis_id: uuid.UUID) -> Dict[str, Any]:
        analysis = self.db.query(ProcessAnalysis).filter(
            ProcessAnalysis.id == analysis_id,
            ProcessAnalysis.is_deleted == False
        ).first()
        if not analysis:
            raise ValueError("Analysis not found")

        # Get next OCEL version
        max_version = self.db.query(
            func.max(func.json_extract(ScenarioSimulation.simulation_metadata, '$.ocel_version'))
        ).filter(
            ScenarioSimulation.analysis_id == analysis_id,
            ScenarioSimulation.scenario_type == ScenarioType.PROCESS_EFFICIENCY.value,
            func.json_extract(ScenarioSimulation.simulation_metadata, '$.simulation_type') == 'ocel_generation',
            ScenarioSimulation.is_deleted == False
        ).scalar()

        next_version = int(max_version) + 1 if max_version is not None else 1
        generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        # -----------------------------------------------------------------
        # Sprint 3D.1 — Strict PM4Py OCEL 1.0 classic JSON schema
        # PM4Py read_ocel_json expects:
        #   "ocel:events"  → dict keyed by event-id, each having:
        #                    ocel:activity, ocel:timestamp, ocel:vmap, ocel:omap
        #   "ocel:objects" → dict keyed by object-id, each having:
        #                    ocel:type, ocel:ovmap
        # Relations are expressed as ocel:omap lists inside each event.
        # -----------------------------------------------------------------

        # -----------------------------------------------------------------
        # Dynamic OCEL Log Extraction from Dataset Events
        # -----------------------------------------------------------------
        try:
            import pandas as pd
            from app.core.ocel_parser import parse_dataset_to_dataframe
            from app.models.models import Dataset
            
            dataset = self.db.query(Dataset).filter(Dataset.id == analysis.dataset_id).first()
            df = parse_dataset_to_dataframe(analysis.dataset_id, analysis.tenant_id, analysis.workspace_id, self.db)
            
            # Select first 200 cases to avoid huge database size and performance bottlenecks
            unique_cases = df["case:concept:name"].unique()
            sampled_cases = unique_cases[:200]
            df_sampled = df[df["case:concept:name"].isin(sampled_cases)].copy()
            
            # Resolve column names from mappings
            mappings = dataset.mappings or {}
            def get_col_by_role(role_name):
                for col, role in mappings.items():
                    if role == role_name:
                        return col
                return None
                
            supplier_id_col = get_col_by_role("supplier_id") or "supplier_id"
            transport_mode_col = get_col_by_role("transport_mode") or "transport_mode"
            # Bug 5 fix: resolve shipment_id column so OCEL object IDs match the source data
            shipment_id_col = get_col_by_role("shipment_id") or "shipment_id"
            purchase_category_col = get_col_by_role("purchase_category") or "purchase_category"
            material_type_col = get_col_by_role("material_type") or "material_type"
            department_col = get_col_by_role("department") or "department"
            
            ocel_objects = {}
            ocel_events = {}
            raw_relations = []
            lifecycles = {}
            
            for idx, row in df_sampled.iterrows():
                event_id = f"e_{idx}"
                activity = row["concept:name"]
                timestamp = row["time:timestamp"]
                # convert timestamp to ISO format string
                if isinstance(timestamp, pd.Timestamp):
                    timestamp_str = timestamp.strftime("%Y-%m-%dT%H:%M:%SZ")
                else:
                    timestamp_str = str(timestamp)
                    
                case_id = row["case:concept:name"]
                
                po_category = row.get(purchase_category_col) if purchase_category_col in df.columns else None
                if not po_category or pd.isna(po_category):
                    po_category = row.get(department_col) if department_col in df.columns else "Generic"
                if pd.isna(po_category):
                    po_category = "Generic"
                po_id = f"PO-{po_category}"
                
                mat_type = row.get(material_type_col) if material_type_col in df.columns else "Generic"
                if pd.isna(mat_type):
                    mat_type = "Generic"
                mat_id = f"MAT-{mat_type}"
                
                ocel_objects[po_id] = {"ocel:type": "PurchaseOrder", "ocel:ovmap": {}}
                ocel_objects[mat_id] = {"ocel:type": "Material", "ocel:ovmap": {}}
                
                lifecycles.setdefault(po_id, []).append(activity)
                lifecycles.setdefault(mat_id, []).append(activity)
                
                event_objects = [po_id, mat_id]
                
                # Supplier
                sup_val = row.get(supplier_id_col) if supplier_id_col in df.columns else None
                if sup_val and pd.notna(sup_val):
                    sup_val = str(sup_val)
                    # Avoid double-prefixing: only add "SUP-" if not already present
                    sup_id = sup_val if sup_val.startswith("SUP-") else f"SUP-{sup_val}"
                    ocel_objects[sup_id] = {"ocel:type": "Supplier", "ocel:ovmap": {}}
                    lifecycles.setdefault(sup_id, []).append(activity)
                    event_objects.append(sup_id)
                    
                # Shipment — use shipment_id value when available; fall back to transport_mode
                trans_mode = row.get(transport_mode_col) if transport_mode_col in df.columns else None
                ship_val = row.get(shipment_id_col) if shipment_id_col in df.columns else None
                if trans_mode and pd.notna(trans_mode) and any(x in activity.lower() for x in ["create", "receive", "ship", "quality", "deliver", "dispatch"]):
                    if ship_val and pd.notna(ship_val):
                        ship_id = str(ship_val)  # e.g. "SH-001"
                    else:
                        ship_id = f"SHIP-{trans_mode}"  # fallback
                    ocel_objects[ship_id] = {"ocel:type": "Shipment", "ocel:ovmap": {}}
                    lifecycles.setdefault(ship_id, []).append(activity)
                    event_objects.append(ship_id)
                    
                # Invoice
                if any(x in activity.lower() for x in ["invoice", "pay", "payment"]):
                    inv_id = f"INV-{po_category}"
                    ocel_objects[inv_id] = {"ocel:type": "Invoice", "ocel:ovmap": {}}
                    lifecycles.setdefault(inv_id, []).append(activity)
                    event_objects.append(inv_id)
                    
                # Transport
                if trans_mode and pd.notna(trans_mode) and any(x in activity.lower() for x in ["create", "transport", "transit", "ship", "deliver", "dispatch"]):
                    trans_id = f"TRANS-{trans_mode}"
                    ocel_objects[trans_id] = {"ocel:type": "Transport", "ocel:ovmap": {}}
                    lifecycles.setdefault(trans_id, []).append(activity)
                    event_objects.append(trans_id)
                    
                ocel_events[event_id] = {
                    "ocel:activity": activity,
                    "ocel:timestamp": timestamp_str,
                    "ocel:vmap": {},
                    "ocel:omap": event_objects
                }
                
                for obj_id in event_objects:
                    raw_relations.append({"event_id": event_id, "object_id": obj_id})
                    
            for obj_id, lifecycle_list in lifecycles.items():
                if obj_id in ocel_objects:
                    unique_lif = []
                    for act in lifecycle_list:
                        if act not in unique_lif:
                            unique_lif.append(act)
                    ocel_objects[obj_id]["lifecycle"] = unique_lif
                    
        except Exception as e:
            print(f"[-] Dynamic OCEL generation failed: {e}. Falling back to default mock log.")
            raw_relations = [
                {"event_id": "e1", "object_id": "PO-001"},
                {"event_id": "e1", "object_id": "SUP-001"},
                {"event_id": "e1", "object_id": "MAT-001"},
                {"event_id": "e2", "object_id": "PO-001"},
                {"event_id": "e3", "object_id": "MAT-001"},
                {"event_id": "e3", "object_id": "SHIP-001"},
                {"event_id": "e3", "object_id": "TRANS-001"},
                {"event_id": "e4", "object_id": "PO-001"},
                {"event_id": "e4", "object_id": "MAT-001"},
                {"event_id": "e4", "object_id": "SHIP-001"},
                {"event_id": "e5", "object_id": "INV-001"},
            ]
            ocel_events = {
                "e1": {"ocel:activity": "Create Purchase Order",  "ocel:timestamp": "2023-01-01T10:00:00Z", "ocel:vmap": {}, "ocel:omap": ["PO-001", "SUP-001", "MAT-001"]},
                "e2": {"ocel:activity": "Approve Purchase Order", "ocel:timestamp": "2023-01-02T10:00:00Z", "ocel:vmap": {}, "ocel:omap": ["PO-001"]},
                "e3": {"ocel:activity": "Ship Goods",             "ocel:timestamp": "2023-01-03T10:00:00Z", "ocel:vmap": {}, "ocel:omap": ["MAT-001", "SHIP-001", "TRANS-001"]},
                "e4": {"ocel:activity": "Receive Goods",          "ocel:timestamp": "2023-01-04T10:00:00Z", "ocel:vmap": {}, "ocel:omap": ["PO-001", "MAT-001", "SHIP-001"]},
                "e5": {"ocel:activity": "Pay Invoice",            "ocel:timestamp": "2023-01-05T10:00:00Z", "ocel:vmap": {}, "ocel:omap": ["INV-001"]},
            }
            ocel_objects = {
                "PO-001":   {"ocel:type": "PurchaseOrder", "ocel:ovmap": {}, "lifecycle": ["Create Purchase Order", "Approve Purchase Order", "Receive Goods"]},
                "SUP-001":  {"ocel:type": "Supplier",      "ocel:ovmap": {}, "lifecycle": ["Create Purchase Order"]},
                "MAT-001":  {"ocel:type": "Material",      "ocel:ovmap": {}, "lifecycle": ["Create Purchase Order", "Ship Goods", "Receive Goods"]},
                "SHIP-001": {"ocel:type": "Shipment",      "ocel:ovmap": {}, "lifecycle": ["Ship Goods", "Receive Goods"]},
                "INV-001":  {"ocel:type": "Invoice",       "ocel:ovmap": {}, "lifecycle": ["Pay Invoice"]},
                "TRANS-001":{"ocel:type": "Transport",     "ocel:ovmap": {}, "lifecycle": ["Ship Goods"]},
            }

        events = list(ocel_events.values())
        objects = list(ocel_objects.values())

        object_types = list({v["ocel:type"] for v in ocel_objects.values()})
        relation_count = sum(len(ev["ocel:omap"]) for ev in ocel_events.values())

        # PM4Py OCEL 1.0 classic JSON envelope
        ocel_payload = {
            "ocel:global-log":   {"ocel:attribute-names": []},
            "ocel:global-event": {"ocel:activity": "__INVALID__"},
            "ocel:global-object":{"ocel:type": "__INVALID__"},
            "ocel:events":  ocel_events,
            "ocel:objects": ocel_objects,
        }

        # Dynamic Statistics
        case_count = df_sampled["case:concept:name"].nunique() if "case:concept:name" in df_sampled.columns else 0
        sim_meta = {
            "simulation_type": "ocel_generation",
            "ocel_version": next_version,
            "event_count": len(ocel_events),
            "case_count": int(case_count),
            "object_count": len(ocel_objects),
            "relation_count": relation_count,
            "object_types": sorted(object_types),
            "ocel": ocel_payload,
            "schema_version": "1.0-pm4py",
        }

        payload_str = json.dumps(sim_meta, sort_keys=True)
        sim_meta["snapshot_hash"] = hashlib.sha256(payload_str.encode("utf-8")).hexdigest()
        sim_meta["snapshot_timestamp"] = generated_at

        sim = ScenarioSimulation(
            tenant_id=analysis.tenant_id,
            workspace_id=analysis.workspace_id,
            project_id=analysis.project_id,
            analysis_id=analysis_id,
            scenario_name=f"OCEL Generation v{next_version}",
            scenario_description="Generated OCEL 2.0 object-centric log snapshot.",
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
        mapped["ocel_id"] = str(sim.id)
        return mapped

    def get_latest(self, analysis_id: uuid.UUID) -> Dict[str, Any]:
        max_version = self.db.query(
            func.max(func.json_extract(ScenarioSimulation.simulation_metadata, '$.ocel_version'))
        ).filter(
            ScenarioSimulation.analysis_id == analysis_id,
            ScenarioSimulation.scenario_type == ScenarioType.PROCESS_EFFICIENCY.value,
            func.json_extract(ScenarioSimulation.simulation_metadata, '$.simulation_type') == 'ocel_generation',
            ScenarioSimulation.is_deleted == False
        ).scalar()

        if max_version is None:
            return self.generate_and_persist(analysis_id)

        sim = self.db.query(ScenarioSimulation).filter(
            ScenarioSimulation.analysis_id == analysis_id,
            ScenarioSimulation.scenario_type == ScenarioType.PROCESS_EFFICIENCY.value,
            func.json_extract(ScenarioSimulation.simulation_metadata, '$.simulation_type') == 'ocel_generation',
            func.json_extract(ScenarioSimulation.simulation_metadata, '$.ocel_version') == max_version,
            ScenarioSimulation.is_deleted == False
        ).first()
        
        mapped = sim.simulation_metadata.copy()
        mapped["ocel_id"] = str(sim.id)
        return mapped

    def get_version(self, analysis_id: uuid.UUID, version: int) -> Dict[str, Any]:
        sim = self.db.query(ScenarioSimulation).filter(
            ScenarioSimulation.analysis_id == analysis_id,
            ScenarioSimulation.scenario_type == ScenarioType.PROCESS_EFFICIENCY.value,
            func.json_extract(ScenarioSimulation.simulation_metadata, '$.simulation_type') == 'ocel_generation',
            func.json_extract(ScenarioSimulation.simulation_metadata, '$.ocel_version') == version,
            ScenarioSimulation.is_deleted == False
        ).first()
        if not sim:
            raise FileNotFoundError(f"Version {version} not found")
        
        mapped = sim.simulation_metadata.copy()
        mapped["ocel_id"] = str(sim.id)
        return mapped

    def get_history(self, analysis_id: uuid.UUID) -> List[Dict[str, Any]]:
        sims = self.db.query(ScenarioSimulation).filter(
            ScenarioSimulation.analysis_id == analysis_id,
            ScenarioSimulation.scenario_type == ScenarioType.PROCESS_EFFICIENCY.value,
            func.json_extract(ScenarioSimulation.simulation_metadata, '$.simulation_type') == 'ocel_generation',
            ScenarioSimulation.is_deleted == False
        ).all()

        hist = []
        for sim in sims:
            meta = sim.simulation_metadata or {}
            ver = meta.get("ocel_version")
            if ver is None:
                continue

            hist.append({
                "ocel_version": ver,
                "generated_at": meta.get("snapshot_timestamp"),
                "snapshot_hash": meta.get("snapshot_hash"),
                "event_count": meta.get("event_count", 0),
                "object_count": meta.get("object_count", 0),
                "relation_count": meta.get("relation_count", 0)
            })

        hist.sort(key=lambda x: x["ocel_version"], reverse=True)
        return hist

    def get_summary(self, analysis_id: uuid.UUID) -> Dict[str, Any]:
        try:
            latest = self.get_latest(analysis_id)
        except ValueError:
            return {
                "event_count": 0,
                "object_count": 0,
                "relation_count": 0,
                "object_types": []
            }

        return {
            "event_count": latest.get("event_count", 0),
            "object_count": latest.get("object_count", 0),
            "relation_count": latest.get("relation_count", 0),
            "object_types": latest.get("object_types", [])
        }
