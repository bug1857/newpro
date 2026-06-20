import json
import os
import tempfile
import time
from uuid import UUID, uuid4
from datetime import datetime
from sqlalchemy.orm import Session
from fastapi import HTTPException
import pm4py
from pm4py.objects.petri_net.importer import importer as pnml_importer

from app.models.models import (
    ConformanceResult, 
    ConformanceDeviation, 
    ReferenceModel, 
    ProcessAnalysis
)
from app.repositories.conformance_repository import ConformanceRepository
from app.repositories.deviation_repository import DeviationRepository
from app.repositories.reference_model_repository import ReferenceModelRepository
from app.core.ocel_parser import parse_dataset_to_dataframe
from app.core.audit import log_activity

SEVERITY_MAP = {
    "missing_activity": "High",
    "unexpected_activity": "Medium",
    "wrong_transition": "Medium",
    "remaining_tokens": "Low",
    "missing_tokens": "High",
    "model_mismatch": "Critical",
    "unknown": "Medium"
}

class ConformanceService:
    def __init__(self, db: Session):
        self.db = db
        self.conformance_repo = ConformanceRepository(db)
        self.deviation_repo = DeviationRepository(db)
        self.ref_model_repo = ReferenceModelRepository(db)

    def run_conformance_check(
        self, 
        analysis_id: UUID, 
        reference_model_id: UUID,
        tenant_id: UUID, 
        workspace_id: UUID, 
        project_id: UUID,
        user_id: UUID
    ) -> dict:
        
        start_time_ms = int(time.time() * 1000)
        
        # Log Conformance Started
        log_activity(
            self.db, 
            user_id=user_id, 
            action="conformance_started", 
            tenant_id=tenant_id, 
            details=f"Started conformance check for Analysis {analysis_id}. Workspace: {workspace_id}, Project: {project_id}"
        )

        # 1. Fetch Analysis and Dataset
        analysis = self.db.query(ProcessAnalysis).filter(
            ProcessAnalysis.id == analysis_id,
            ProcessAnalysis.tenant_id == tenant_id
        ).first()
        if not analysis:
            raise HTTPException(status_code=404, detail="Process analysis not found")

        # 2. Fetch Reference Model
        ref_model = self.ref_model_repo.get_by_id(reference_model_id, tenant_id)
        if not ref_model:
            # Create a failed result
            self._save_failed_result(
                analysis_id=analysis_id,
                tenant_id=tenant_id,
                workspace_id=workspace_id,
                project_id=project_id,
                failure_reason="model_load_failure",
                dataset_id=analysis.dataset_id,
                analysis_version=analysis.analysis_version,
                reference_model_id=reference_model_id
            )
            raise HTTPException(status_code=404, detail="Reference model not found")
        
        if ref_model.workspace_id != workspace_id or ref_model.project_id != project_id:
            self._save_failed_result(
                analysis_id=analysis_id,
                tenant_id=tenant_id,
                workspace_id=workspace_id,
                project_id=project_id,
                failure_reason="model_load_failure",
                dataset_id=analysis.dataset_id,
                analysis_version=analysis.analysis_version,
                reference_model_id=reference_model_id,
                reference_model_version=ref_model.version
            )
            raise HTTPException(status_code=403, detail="Reference model belongs to a different workspace or project")

        try:
            # 3. Load Event Log
            df = parse_dataset_to_dataframe(analysis.dataset_id, tenant_id, workspace_id, self.db)
            if df.empty:
                raise Exception("Event log is empty")

            # 4. Load Reference Model PM4Py Net
            model_def = ref_model.model_definition
            if "format" not in model_def or "content" not in model_def:
                raise Exception("Invalid reference model definition format")
            
            if model_def["format"] == "pnml":
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pnml") as tmp:
                    tmp.write(model_def["content"].encode('utf-8'))
                    tmp_path = tmp.name
                try:
                    net, im, fm = pnml_importer.apply(tmp_path)
                finally:
                    os.unlink(tmp_path)
            else:
                raise Exception(f"Unsupported model format: {model_def['format']}")

            # 5. Execute Conformance Checking
            try:
                diagnostics = pm4py.conformance_diagnostics_token_based_replay(df, net, im, fm)
                fitness_res = pm4py.fitness_token_based_replay(df, net, im, fm)
            except Exception as replay_err:
                self._save_failed_result(
                    analysis_id=analysis_id,
                    tenant_id=tenant_id,
                    workspace_id=workspace_id,
                    project_id=project_id,
                    failure_reason="replay_failure",
                    dataset_id=analysis.dataset_id,
                    analysis_version=analysis.analysis_version,
                    reference_model_id=reference_model_id,
                    reference_model_version=ref_model.version
                )
                raise replay_err

            try:
                precision = pm4py.precision_token_based_replay(df, net, im, fm)
            except Exception as prec_err:
                self._save_failed_result(
                    analysis_id=analysis_id,
                    tenant_id=tenant_id,
                    workspace_id=workspace_id,
                    project_id=project_id,
                    failure_reason="precision_failure",
                    dataset_id=analysis.dataset_id,
                    analysis_version=analysis.analysis_version,
                    reference_model_id=reference_model_id,
                    reference_model_version=ref_model.version
                )
                raise prec_err

            fitness_score = fitness_res.get("average_trace_fitness", 0.0)

            execution_time = int(time.time() * 1000) - start_time_ms
            diagnostic_trace_count = len(diagnostics)
            non_conforming_trace_count = sum(1 for t in diagnostics if not t.get("trace_is_fit", True))

            # 6. Create Result Record
            result = ConformanceResult(
                id=uuid4(),
                analysis_id=analysis_id,
                tenant_id=tenant_id,
                workspace_id=workspace_id,
                project_id=project_id,
                fitness_score=float(fitness_score),
                precision_score=float(precision),
                carbon_fitness_score=0.0, 
                carbon_budget=0.0,
                actual_emissions=0.0,
                excess_emissions=0.0,
                budget_exceeded=False,
                conformance_method="token_replay",
                execution_time_ms=execution_time,
                diagnostic_trace_count=diagnostic_trace_count,
                non_conforming_trace_count=non_conforming_trace_count,
                reference_model_version=ref_model.version,
                reference_model_id=ref_model.id,
                dataset_id=analysis.dataset_id,
                analysis_version=analysis.analysis_version,
                created_at=datetime.utcnow()
            )
            self.conformance_repo.create(result)

            # 7. Extract & Persist Deviations
            case_names = df["case:concept:name"].unique()
            deviations_to_insert = []
            
            for i, trace_res in enumerate(diagnostics):
                if not trace_res["trace_is_fit"]:
                    case_id = str(case_names[i]) if i < len(case_names) else f"Trace_{i}"
                    
                    # Convert trace execution diagnostics for serialization
                    diagnostics_summary = {
                        "trace_fitness": trace_res.get("trace_fitness", 0.0),
                        "missing_tokens": trace_res.get("missing_tokens", 0),
                        "remaining_tokens": trace_res.get("remaining_tokens", 0),
                        "produced_tokens": trace_res.get("produced_tokens", 0),
                        "consumed_tokens": trace_res.get("consumed_tokens", 0)
                    }
                    
                    # Log Wrong Transitions (Transitions with Problems)
                    for t in trace_res.get("transitions_with_problems", []):
                        activity_name = str(t.label) if t.label else str(t.name)
                        dev_type = "wrong_transition"
                        dev = ConformanceDeviation(
                            id=uuid4(),
                            result_id=result.id,
                            analysis_id=analysis_id,
                            tenant_id=tenant_id,
                            workspace_id=workspace_id,
                            project_id=project_id,
                            case_id=case_id,
                            activity_name=activity_name,
                            deviation_type=dev_type,
                            severity=SEVERITY_MAP.get(dev_type, "Medium"),
                            trace_reference=case_id,
                            evidence_payload={
                                "trace_id": case_id,
                                "activity": activity_name,
                                "replay_diagnostics": diagnostics_summary,
                                "transition_evidence": f"Transition '{activity_name}' failed to fire in trace."
                            },
                            created_at=datetime.utcnow()
                        )
                        deviations_to_insert.append(dev)
                    
                    # Check Trace Level Missing Tokens
                    if trace_res.get("missing_tokens", 0) > 0:
                        dev_type = "missing_tokens"
                        dev = ConformanceDeviation(
                            id=uuid4(),
                            result_id=result.id,
                            analysis_id=analysis_id,
                            tenant_id=tenant_id,
                            workspace_id=workspace_id,
                            project_id=project_id,
                            case_id=case_id,
                            activity_name="Trace Level Execution",
                            deviation_type=dev_type,
                            severity=SEVERITY_MAP.get(dev_type, "High"),
                            trace_reference=case_id,
                            evidence_payload={
                                "trace_id": case_id,
                                "activity": "Trace Level Execution",
                                "replay_diagnostics": diagnostics_summary,
                                "transition_evidence": f"Missing tokens count: {trace_res.get('missing_tokens')}"
                            },
                            created_at=datetime.utcnow()
                        )
                        deviations_to_insert.append(dev)
                        
                    # Check Trace Level Remaining Tokens
                    if trace_res.get("remaining_tokens", 0) > 0:
                        dev_type = "remaining_tokens"
                        dev = ConformanceDeviation(
                            id=uuid4(),
                            result_id=result.id,
                            analysis_id=analysis_id,
                            tenant_id=tenant_id,
                            workspace_id=workspace_id,
                            project_id=project_id,
                            case_id=case_id,
                            activity_name="Trace Level Execution",
                            deviation_type=dev_type,
                            severity=SEVERITY_MAP.get(dev_type, "Low"),
                            trace_reference=case_id,
                            evidence_payload={
                                "trace_id": case_id,
                                "activity": "Trace Level Execution",
                                "replay_diagnostics": diagnostics_summary,
                                "transition_evidence": f"Remaining tokens count: {trace_res.get('remaining_tokens')}"
                            },
                            created_at=datetime.utcnow()
                        )
                        deviations_to_insert.append(dev)
                        
            if deviations_to_insert:
                self.deviation_repo.create_all(deviations_to_insert)


            if deviations_to_insert:
                log_activity(
                    self.db, 
                    user_id=user_id, 
                    action="deviation_detected", 
                    tenant_id=tenant_id, 
                    details=f"Detected {len(deviations_to_insert)} deviations for Analysis {analysis_id}. Workspace: {workspace_id}, Project: {project_id}"
                )
            
            log_activity(
                self.db, 
                user_id=user_id, 
                action="conformance_completed", 
                tenant_id=tenant_id, 
                details=f"Conformance completed with fitness {fitness_score:.2f} for Analysis {analysis_id}. Workspace: {workspace_id}, Project: {project_id}"
            )

            return self.get_conformance_result(analysis_id, tenant_id)

        except Exception as e:
            self._save_failed_result(
                analysis_id=analysis_id,
                tenant_id=tenant_id,
                workspace_id=workspace_id,
                project_id=project_id,
                failure_reason="persistence_failure",
                dataset_id=analysis.dataset_id if analysis else None,
                analysis_version=analysis.analysis_version if analysis else None,
                reference_model_id=reference_model_id,
                reference_model_version=ref_model.version if ref_model else None
            )
            log_activity(
                self.db, 
                user_id=user_id, 
                action="conformance_failed", 
                tenant_id=tenant_id, 
                details=f"Conformance failed for Analysis {analysis_id}: {str(e)[:400]}"
            )
            raise HTTPException(status_code=500, detail=f"Conformance checking failed: {str(e)}")

    def _save_failed_result(
        self,
        analysis_id: UUID,
        tenant_id: UUID,
        workspace_id: UUID,
        project_id: UUID,
        failure_reason: str,
        dataset_id: UUID = None,
        analysis_version: int = None,
        reference_model_id: UUID = None,
        reference_model_version: int = None
    ):
        result = ConformanceResult(
            id=uuid4(),
            analysis_id=analysis_id,
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            project_id=project_id,
            fitness_score=0.0,
            precision_score=0.0,
            carbon_fitness_score=0.0,
            carbon_budget=0.0,
            actual_emissions=0.0,
            excess_emissions=0.0,
            budget_exceeded=False,
            conformance_method="token_replay",
            reference_model_id=reference_model_id,
            reference_model_version=reference_model_version,
            dataset_id=dataset_id,
            analysis_version=analysis_version,
            failure_reason=failure_reason,
            created_at=datetime.utcnow()
        )
        self.conformance_repo.create(result)

    def get_conformance_result(self, analysis_id: UUID, tenant_id: UUID) -> dict:
        result = self.conformance_repo.get_by_analysis(analysis_id, tenant_id)
        if not result:
            return None
        return {
            "id": result.id,
            "analysis_id": result.analysis_id,
            "tenant_id": result.tenant_id,
            "workspace_id": result.workspace_id,
            "project_id": result.project_id,
            "fitness_score": result.fitness_score,
            "precision_score": result.precision_score,
            "carbon_fitness_score": result.carbon_fitness_score,
            "carbon_budget": result.carbon_budget,
            "actual_emissions": result.actual_emissions,
            "excess_emissions": result.excess_emissions,
            "budget_exceeded": result.budget_exceeded,
            "conformance_method": result.conformance_method,
            "execution_time_ms": result.execution_time_ms,
            "diagnostic_trace_count": result.diagnostic_trace_count,
            "non_conforming_trace_count": result.non_conforming_trace_count,
            "reference_model_version": result.reference_model_version,
            "reference_model_id": result.reference_model_id,
            "failure_reason": result.failure_reason,
            "dataset_id": result.dataset_id,
            "analysis_version": result.analysis_version,
            "created_at": result.created_at
        }
