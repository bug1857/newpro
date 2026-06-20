import enum
import json
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from fastapi import HTTPException

from app.models.models import ScenarioSimulation, CarbonForecast, ConformanceResult, CarbonAttribution, ScenarioType
from app.repositories.scenario_simulation_repository import ScenarioSimulationRepository
from app.core.audit import log_activity

class ScenarioSimulationService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ScenarioSimulationRepository(db)

    def run_simulation(
        self,
        tenant_id: UUID,
        workspace_id: UUID,
        project_id: UUID,
        analysis_id: Optional[UUID],
        scenario_name: str,
        scenario_type: str,
        baseline_reduction_percent: float,
        user_id: UUID,
        scenario_description: Optional[str] = None
    ) -> ScenarioSimulation:
        # 0. Service validation for ScenarioType
        if scenario_type not in [e.value for e in ScenarioType]:
            raise ValueError(f"Invalid scenario_type: {scenario_type}")

        # 1. Baseline retrieval & Missing Baseline Protection
        baseline_emissions = None
        baseline_source = None
        forecast = None
        simulation_confidence_score = 70.0  # Default for historical emission baselines

        # A. Check CarbonForecast (latest for the project)
        forecast = self.db.query(CarbonForecast).filter(
            CarbonForecast.project_id == project_id,
            CarbonForecast.is_deleted == False
        ).order_by(CarbonForecast.created_at.desc()).first()

        if forecast:
            # Verify forecast dependency ownership
            if (forecast.tenant_id != tenant_id or 
                forecast.workspace_id != workspace_id or 
                forecast.project_id != project_id):
                raise HTTPException(status_code=404, detail="Resource not found")

            baseline_emissions = forecast.predicted_emissions
            baseline_source = "forecast"
            simulation_confidence_score = forecast.forecast_confidence_score
        else:
            # B. Check ConformanceResult (latest for the project)
            conformance = self.db.query(ConformanceResult).filter(
                ConformanceResult.project_id == project_id,
                ConformanceResult.tenant_id == tenant_id
            ).order_by(ConformanceResult.created_at.desc()).first()

            if conformance:
                baseline_emissions = conformance.actual_emissions
                baseline_source = "conformance"
            else:
                # C. Check CarbonAttribution (sum of emissions for the project)
                attr_sum = self.db.query(func.sum(CarbonAttribution.emissions)).filter(
                    CarbonAttribution.project_id == project_id,
                    CarbonAttribution.tenant_id == tenant_id
                ).scalar()

                if attr_sum is not None:
                    baseline_emissions = attr_sum
                    baseline_source = "carbon_attribution"

        # If no baseline is available across all three sources, raise HTTPException
        if baseline_emissions is None:
            raise HTTPException(status_code=400, detail="No baseline emissions available")

        # 2. Simulation Formula
        simulated_emissions = baseline_emissions * (1.0 - baseline_reduction_percent / 100.0)
        emission_reduction = baseline_emissions - simulated_emissions

        # 3. Confidence Score bounds enforcement
        simulation_confidence_score = max(0.0, min(100.0, float(simulation_confidence_score)))

        # 4. Simulation Metadata context with versioning
        metadata = {
            "simulation_version": 1,
            "baseline_source": baseline_source,
            "reduction_percent": baseline_reduction_percent,
            "confidence_score": simulation_confidence_score
        }
        if baseline_source == "forecast" and forecast:
            metadata["forecast_period"] = forecast.forecast_period

        # 5. Versioning (append-only creation of ScenarioSimulation)
        simulation = ScenarioSimulation(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            project_id=project_id,
            analysis_id=analysis_id,
            scenario_name=scenario_name,
            scenario_description=scenario_description,
            input_parameters={
                "baseline_reduction_percent": baseline_reduction_percent,
                "scenario_type": scenario_type
            },
            baseline_emissions=baseline_emissions,
            simulated_emissions=simulated_emissions,
            emission_reduction=emission_reduction,
            reduction_percentage=baseline_reduction_percent,
            scenario_type=scenario_type,
            simulation_confidence_score=simulation_confidence_score,
            simulation_metadata=metadata
        )

        created_sim = self.repo.create(simulation)

        # 6. Audit Logging with structured payload (no emissions values stored)
        payload_dict = {
            "simulation_id": str(created_sim.id),
            "scenario_type": scenario_type,
            "baseline_source": baseline_source,
            "reduction_percentage": baseline_reduction_percent
        }
        log_activity(
            self.db,
            user_id=user_id,
            action="simulation_executed",
            tenant_id=tenant_id,
            details=json.dumps(payload_dict)
        )

        return created_sim

    def retrieve_simulation(self, analysis_id: UUID, tenant_id: UUID) -> List[ScenarioSimulation]:
        return self.repo.list_by_analysis(analysis_id, tenant_id)
