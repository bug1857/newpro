"""
OCEL Interoperability Service – Phase 6 / Sprint 3D.1
-------------------------------------------------------
Sprint 3D.1 changes:
  - _calculate_statistics handles PM4Py OCEL 1.0 dict-keyed format
  - validate_ocel uses strict OCEL 1.0 key checks
  - pm4py_roundtrip_validation() performs live PM4Py ingest + write-back
  - export_ocel_wrapper reports pm4py_validation_passed
"""
import json
import hashlib
import tempfile
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.models import ScenarioSimulation, ScenarioType
from app.repositories.scenario_simulation_repository import ScenarioSimulationRepository


class OcelInteroperabilityService:
    """Service for OCEL Export / Import / Validation / Inspection."""

    SIMULATION_TYPE_GENERATION = "ocel_generation"
    SIMULATION_TYPE_IMPORT = "ocel_import"

    def __init__(self, db: Session):
        self.db = db
        self.repo = ScenarioSimulationRepository(db)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _canonical_json(payload: Any) -> str:
        """Deterministic JSON for hashing (sorted keys, compact)."""
        return json.dumps(payload, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _sha256(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def _get_latest_generation_sim(self, analysis_id: UUID) -> Optional[ScenarioSimulation]:
        """Return the latest ocel_generation row for this analysis."""
        return (
            self.db.query(ScenarioSimulation)
            .filter(
                ScenarioSimulation.analysis_id == analysis_id,
                ScenarioSimulation.scenario_type == ScenarioType.PROCESS_EFFICIENCY.value,
                ScenarioSimulation.is_deleted == False,
                func.json_extract(
                    ScenarioSimulation.simulation_metadata, "$.simulation_type"
                ) == self.SIMULATION_TYPE_GENERATION,
            )
            .order_by(ScenarioSimulation.created_at.desc())
            .first()
        )

    def _get_import_sims(self, analysis_id: UUID) -> List[ScenarioSimulation]:
        """Return all ocel_import rows for this analysis, newest first."""
        all_sims = (
            self.db.query(ScenarioSimulation)
            .filter(
                ScenarioSimulation.analysis_id == analysis_id,
                ScenarioSimulation.is_deleted == False,
            )
            .order_by(ScenarioSimulation.created_at.desc())
            .all()
        )
        return [
            s for s in all_sims
            if (s.simulation_metadata or {}).get("simulation_type") == self.SIMULATION_TYPE_IMPORT
        ]

    # ------------------------------------------------------------------
    # PM4Py roundtrip validation (Sprint 3D.1)
    # ------------------------------------------------------------------

    def pm4py_roundtrip_validation(self, ocel_body: Dict[str, Any]) -> Dict[str, Any]:
        """
        Write ocel_body to a temp file and ingest via pm4py.read_ocel_json().
        Then write it back via pm4py.write_ocel_json() and re-read it.

        Returns:
            {
                "passed": bool,
                "ingest_event_count": int,
                "ingest_object_count": int,
                "ingest_object_types": [...],
                "roundtrip_event_count": int,
                "roundtrip_object_count": int,
                "error": str | None
            }
        """
        result: Dict[str, Any] = {
            "passed": False,
            "ingest_event_count": 0,
            "ingest_object_count": 0,
            "ingest_object_types": [],
            "roundtrip_event_count": 0,
            "roundtrip_object_count": 0,
            "error": None,
        }

        tmp_in = tmp_out_base = None
        try:
            import pm4py

            # Write OCEL body to temp file for ingest
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".jsonocel", delete=False, encoding="utf-8"
            ) as f:
                json.dump(ocel_body, f, default=str)
                tmp_in = f.name

            # Ingest step
            ocel_obj = pm4py.read_ocel_json(tmp_in)
            result["ingest_event_count"] = len(ocel_obj.events)
            result["ingest_object_count"] = len(ocel_obj.objects)
            result["ingest_object_types"] = sorted(list(pm4py.ocel_get_object_types(ocel_obj)))

            # Write-back step
            # NOTE: pm4py.write_ocel_json() appends ".jsonocel" if the path doesn't end with it.
            # We use a base path WITHOUT extension; PM4Py produces base_path + ".jsonocel".
            fd, tmp_out_base = tempfile.mkstemp()
            os.close(fd)
            os.unlink(tmp_out_base)  # remove the placeholder; PM4Py will create the real file
            pm4py.write_ocel_json(ocel_obj, tmp_out_base)
            actual_out = tmp_out_base + ".jsonocel"

            if not os.path.exists(actual_out) or os.path.getsize(actual_out) == 0:
                result["error"] = "PM4Py write_ocel_json produced an empty or missing output file."
                return result

            # Re-read (roundtrip)
            ocel_rt = pm4py.read_ocel_json(actual_out)
            result["roundtrip_event_count"] = len(ocel_rt.events)
            result["roundtrip_object_count"] = len(ocel_rt.objects)

            # Assert counts are preserved
            if (
                result["ingest_event_count"] == result["roundtrip_event_count"]
                and result["ingest_object_count"] == result["roundtrip_object_count"]
            ):
                result["passed"] = True
            else:
                result["error"] = (
                    f"Roundtrip count mismatch: "
                    f"events {result['ingest_event_count']} → {result['roundtrip_event_count']}, "
                    f"objects {result['ingest_object_count']} → {result['roundtrip_object_count']}"
                )

        except Exception as exc:
            result["error"] = f"{type(exc).__name__}: {str(exc)}"
        finally:
            for path in [tmp_in, tmp_out_base, (tmp_out_base + ".jsonocel") if tmp_out_base else None]:
                if path and os.path.exists(path):
                    try:
                        os.unlink(path)
                    except OSError:
                        pass

        return result

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate_ocel(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate an OCEL export wrapper.

        Accepts the full wrapper structure:
            { "metadata": {...}, "simulation_metadata": {...},
              "pm4py_compatible": True, "ocel": {...} }

        Returns:
            { "valid": bool, "errors": [...], "warnings": [...],
              "statistics": { "error_count": int, "warning_count": int } }
        """
        errors: List[str] = []
        warnings: List[str] = []

        required_top = {"metadata", "simulation_metadata", "pm4py_compatible", "ocel"}
        missing_top = required_top - payload.keys()
        if missing_top:
            errors.append(f"Missing required top-level keys: {sorted(missing_top)}")

        ocel_body = payload.get("ocel", {})
        if not isinstance(ocel_body, dict):
            errors.append("'ocel' field must be a JSON object.")
        else:
            # Validate OCEL 1.0 classic JSON structure (PM4Py canonical)
            if "ocel:events" not in ocel_body:
                errors.append("OCEL body missing required key 'ocel:events'.")
            elif not isinstance(ocel_body["ocel:events"], dict):
                errors.append("'ocel:events' must be a dict keyed by event ID (OCEL 1.0 classic format).")

            if "ocel:objects" not in ocel_body:
                errors.append("OCEL body missing required key 'ocel:objects'.")
            elif not isinstance(ocel_body["ocel:objects"], dict):
                errors.append("'ocel:objects' must be a dict keyed by object ID (OCEL 1.0 classic format).")

            # Spot-check first event structure
            events_dict: dict = ocel_body.get("ocel:events", {})
            if events_dict:
                first_ev = next(iter(events_dict.values()))
                for fk in ["ocel:activity", "ocel:timestamp", "ocel:omap"]:
                    if fk not in first_ev:
                        warnings.append(f"Event missing recommended field '{fk}'.")

            # Spot-check first object structure
            objects_dict: dict = ocel_body.get("ocel:objects", {})
            if objects_dict:
                first_obj = next(iter(objects_dict.values()))
                for fk in ["ocel:type", "ocel:ovmap"]:
                    if fk not in first_obj:
                        warnings.append(f"Object missing recommended field '{fk}'.")

        if not payload.get("pm4py_compatible", False):
            warnings.append("pm4py_compatible flag is False or missing.")

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "statistics": {
                "error_count": len(errors),
                "warning_count": len(warnings),
            },
        }

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def export_ocel_wrapper(self, analysis_id: UUID, run_pm4py_validation: bool = False) -> Dict[str, Any]:
        """
        Build and return the full OCEL export wrapper for the latest snapshot.
        Optionally runs PM4Py roundtrip validation (run_pm4py_validation=True).
        """
        sim = self._get_latest_generation_sim(analysis_id)
        if not sim:
            raise HTTPException(
                status_code=404,
                detail=(
                    f"No OCEL snapshot found for analysis {analysis_id}. "
                    f"Generate one first via POST /api/v1/ocel/{analysis_id}/generate"
                ),
            )

        sim_meta: dict = sim.simulation_metadata or {}
        ocel_body: dict = sim_meta.get("ocel", {})

        snapshot_hash = self._sha256(self._canonical_json(ocel_body))
        snapshot_timestamp = (
            sim.created_at.isoformat()
            if sim.created_at
            else datetime.now(timezone.utc).isoformat()
        )

        metadata = {
            "analysis_id": str(analysis_id),
            "ocel_version": sim_meta.get("ocel_version", 1),
            "export_format_version": 1,
            "schema_version": sim_meta.get("schema_version", "1.0-pm4py"),
            "source_conformance_version": sim_meta.get("source_conformance_version", 1),
            "source_object_carbon_version": sim_meta.get("source_object_carbon_version", 1),
            "source_object_interaction_version": sim_meta.get("source_object_interaction_version", 1),
            "source_object_simulation_version": sim_meta.get("source_object_simulation_version", 1),
            "snapshot_hash": snapshot_hash,
            "snapshot_timestamp": snapshot_timestamp,
        }

        wrapper: Dict[str, Any] = {
            "metadata": metadata,
            "simulation_metadata": sim_meta,
            "pm4py_compatible": True,
            "ocel": ocel_body,
        }

        if run_pm4py_validation:
            pm4py_result = self.pm4py_roundtrip_validation(ocel_body)
            wrapper["pm4py_validation"] = pm4py_result
            wrapper["pm4py_compatible"] = pm4py_result["passed"]

        return wrapper

    # ------------------------------------------------------------------
    # Import
    # ------------------------------------------------------------------

    def import_ocel(
        self,
        payload: Dict[str, Any],
        analysis_id: UUID,
        user_context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Validate and persist an OCEL export wrapper as a new import snapshot.
        Returns a summary dict (JSON-serialisable).
        """
        validation = self.validate_ocel(payload)
        if not validation["valid"]:
            raise HTTPException(status_code=400, detail=validation)

        ocel_body = payload.get("ocel", {})
        snapshot_hash = self._sha256(self._canonical_json(ocel_body))
        now_ts = datetime.now(timezone.utc).isoformat()

        existing_imports = self._get_import_sims(analysis_id)
        import_version = len(existing_imports) + 1

        stored_meta = {
            "simulation_type": self.SIMULATION_TYPE_IMPORT,
            "import_version": import_version,
            "ocel_version": payload.get("metadata", {}).get("ocel_version", 1),
            "snapshot_hash": snapshot_hash,
            "snapshot_timestamp": now_ts,
            "validation": validation,
            "ocel": ocel_body,
            "source_metadata": payload.get("metadata", {}),
            "pm4py_compatible": payload.get("pm4py_compatible", True),
        }

        from app.models.models import ProcessAnalysis
        analysis = self.db.query(ProcessAnalysis).filter(
            ProcessAnalysis.id == analysis_id
        ).first()
        if not analysis:
            raise HTTPException(status_code=404, detail=f"Analysis {analysis_id} not found.")

        new_sim = ScenarioSimulation(
            tenant_id=analysis.tenant_id,
            workspace_id=analysis.workspace_id,
            project_id=analysis.project_id,
            analysis_id=analysis_id,
            scenario_name=f"OCEL Import v{import_version}",
            scenario_description="Imported OCEL snapshot via interoperability endpoint.",
            input_parameters={},
            baseline_emissions=0.0,
            simulated_emissions=0.0,
            emission_reduction=0.0,
            reduction_percentage=0.0,
            scenario_type=ScenarioType.PROCESS_EFFICIENCY.value,
            simulation_confidence_score=100.0,
            simulation_metadata=stored_meta,
        )
        self.db.add(new_sim)
        self.db.commit()
        self.db.refresh(new_sim)

        return {
            "id": str(new_sim.id),
            "analysis_id": str(analysis_id),
            "import_version": import_version,
            "snapshot_hash": snapshot_hash,
            "snapshot_timestamp": now_ts,
            "validation": validation,
            "pm4py_compatible": True,
        }

    # ------------------------------------------------------------------
    # Inspection
    # ------------------------------------------------------------------

    def inspect_ocel(self, analysis_id: UUID) -> Dict[str, Any]:
        """Return detailed statistics for the latest OCEL generation snapshot."""
        sim = self._get_latest_generation_sim(analysis_id)
        if not sim:
            raise HTTPException(
                status_code=404,
                detail=f"No OCEL snapshot found for analysis {analysis_id}.",
            )
        sim_meta = sim.simulation_metadata or {}
        ocel_body = sim_meta.get("ocel", {})
        stats = self._calculate_statistics(ocel_body)
        stats["ocel_version"] = sim_meta.get("ocel_version", 1)
        stats["snapshot_hash"] = sim_meta.get("snapshot_hash")
        stats["snapshot_timestamp"] = sim_meta.get("snapshot_timestamp")
        stats["schema_version"] = sim_meta.get("schema_version", "1.0-pm4py")
        return stats

    # ------------------------------------------------------------------
    # Import History
    # ------------------------------------------------------------------

    def get_import_history(self, analysis_id: UUID) -> List[Dict[str, Any]]:
        """Return all import snapshots for an analysis, newest first."""
        sims = self._get_import_sims(analysis_id)
        history = []
        for sim in sims:
            meta = sim.simulation_metadata or {}
            history.append({
                "id": str(sim.id),
                "import_version": meta.get("import_version"),
                "ocel_version": meta.get("ocel_version"),
                "snapshot_hash": meta.get("snapshot_hash"),
                "snapshot_timestamp": meta.get("snapshot_timestamp"),
                "pm4py_compatible": meta.get("pm4py_compatible", True),
                "validation_summary": {
                    "error_count": (meta.get("validation") or {}).get("statistics", {}).get("error_count", 0),
                    "warning_count": (meta.get("validation") or {}).get("statistics", {}).get("warning_count", 0),
                },
            })
        return history

    # ------------------------------------------------------------------
    # Statistics helper — handles PM4Py OCEL 1.0 dict-keyed format
    # ------------------------------------------------------------------

    def _calculate_statistics(self, ocel_body: Dict[str, Any]) -> Dict[str, Any]:
        """
        Compute OCEL statistics.

        Supports:
          - PM4Py OCEL 1.0 classic format: ocel:events / ocel:objects as dicts
          - Legacy list format: objects / events as lists (backward compat)
        """
        # ---- events ----
        events_raw = ocel_body.get("ocel:events") or ocel_body.get("events") or {}
        if isinstance(events_raw, dict):
            events_list = list(events_raw.values())
        else:
            events_list = list(events_raw)

        # ---- objects ----
        objects_raw = ocel_body.get("ocel:objects") or ocel_body.get("objects") or {}
        if isinstance(objects_raw, dict):
            objects_list = list(objects_raw.values())
            object_ids = set(ocel_body["ocel:objects"].keys()) if "ocel:objects" in ocel_body else set()
        else:
            objects_list = list(objects_raw)
            object_ids = {o.get("object_id") or o.get("id") for o in objects_list}

        # ---- relation count ----
        # OCEL 1.0: stored in ocel:omap per event
        relation_count = sum(len(ev.get("ocel:omap", [])) for ev in events_list)
        if relation_count == 0:
            # fallback: legacy relations list or object_refs
            relations_list = ocel_body.get("relations", [])
            if relations_list:
                relation_count = len(relations_list)
            else:
                relation_count = sum(len(ev.get("object_refs", [])) for ev in events_list)

        # ---- object types ----
        object_types: List[str] = sorted(list({
            o.get("ocel:type") or o.get("object_type") or o.get("type", "")
            for o in objects_list
            if o.get("ocel:type") or o.get("object_type") or o.get("type")
        }))

        # ---- lifecycle stats ----
        lifecycles = []
        for obj in objects_list:
            lc = obj.get("lifecycle")
            if isinstance(lc, list) and lc:
                lifecycles.append(len(lc))

        avg_lifecycle = round(sum(lifecycles) / len(lifecycles), 4) if lifecycles else 0.0

        # ---- orphan detection ----
        # Objects never referenced by any event
        if isinstance(events_raw, dict):
            event_refs = {
                obj_id
                for ev in events_list
                for obj_id in ev.get("ocel:omap", [])
            }
        else:
            event_refs = {
                ref
                for ev in events_list
                for ref in ev.get("object_refs", [])
            }

        if isinstance(objects_raw, dict):
            obj_id_set = set(objects_raw.keys())
        else:
            obj_id_set = {o.get("object_id") or o.get("id") for o in objects_list}

        orphan_objects = len(obj_id_set - event_refs)
        orphan_events = len([ev for ev in events_list if not ev.get("ocel:omap") and not ev.get("object_refs")])

        return {
            "object_count": len(objects_list),
            "event_count": len(events_list),
            "relation_count": relation_count,
            "object_types": object_types,
            "average_lifecycle_length": avg_lifecycle,
            "max_lifecycle_length": max(lifecycles) if lifecycles else 0,
            "min_lifecycle_length": min(lifecycles) if lifecycles else 0,
            "orphan_objects": orphan_objects,
            "orphan_events": orphan_events,
        }
