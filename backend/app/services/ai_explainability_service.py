from uuid import UUID
from sqlalchemy.orm import Session
from typing import List, Optional
import json
from fastapi import HTTPException

from app.models.models import (
    AiExplainability,
    ExplainabilityType,
    AiInsight,
    CarbonForecast,
    ScenarioSimulation,
    AiRecommendation,
    RecommendationEvidence
)
from app.repositories.ai_explainability_repository import AiExplainabilityRepository
from app.core.audit import log_activity

EXPLAINABILITY_METADATA_VERSION = 1

class AiExplainabilityService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = AiExplainabilityRepository(db)

    def generate_explanation(
        self,
        tenant_id: UUID,
        workspace_id: UUID,
        project_id: UUID,
        analysis_id: Optional[UUID],
        entity_type: str,
        entity_id: UUID,
        user_id: UUID
    ) -> AiExplainability:
        # Enforce Entity-Type Validation at the Service Layer
        if entity_type not in [e.value for e in ExplainabilityType]:
            raise HTTPException(status_code=400, detail="Invalid entity type")

        explanation_payload = {}

        if entity_type == ExplainabilityType.INSIGHT.value:
            insight = self.db.query(AiInsight).filter(
                AiInsight.id == entity_id,
                AiInsight.is_deleted == False
            ).first()
            if not insight:
                raise HTTPException(status_code=404, detail="Resource not found")

            # Ownership Validation
            if (
                insight.tenant_id != tenant_id
                or insight.workspace_id != workspace_id
                or insight.project_id != project_id
            ):
                raise HTTPException(status_code=404, detail="Resource not found")
            if analysis_id is not None and insight.analysis_id != analysis_id:
                raise HTTPException(status_code=404, detail="Resource not found")

            explanation_payload = {
                "version": EXPLAINABILITY_METADATA_VERSION,
                "entity_type": "INSIGHT",
                "source_reference": str(insight.source_reference) if insight.source_reference else None,
                "insight_type": str(insight.insight_type),
                "severity": str(insight.severity),
                "confidence_score": str(insight.confidence_score),
                "metadata": insight.insight_metadata or {}
            }

        elif entity_type == ExplainabilityType.FORECAST.value:
            forecast = self.db.query(CarbonForecast).filter(
                CarbonForecast.id == entity_id,
                CarbonForecast.is_deleted == False
            ).first()
            if not forecast:
                raise HTTPException(status_code=404, detail="Resource not found")

            # Ownership Validation
            if (
                forecast.tenant_id != tenant_id
                or forecast.workspace_id != workspace_id
                or forecast.project_id != project_id
            ):
                raise HTTPException(status_code=404, detail="Resource not found")
            if analysis_id is not None and forecast.analysis_id != analysis_id:
                raise HTTPException(status_code=404, detail="Resource not found")

            explanation_payload = {
                "version": EXPLAINABILITY_METADATA_VERSION,
                "entity_type": "FORECAST",
                "forecast_method": str(forecast.forecast_method),
                "forecast_period": str(forecast.forecast_period),
                "predicted_emissions": str(forecast.predicted_emissions),
                "confidence_score": str(forecast.forecast_confidence_score),
                "metadata": {}
            }

        elif entity_type == ExplainabilityType.SIMULATION.value:
            simulation = self.db.query(ScenarioSimulation).filter(
                ScenarioSimulation.id == entity_id,
                ScenarioSimulation.is_deleted == False
            ).first()
            if not simulation:
                raise HTTPException(status_code=404, detail="Resource not found")

            # Ownership Validation
            if (
                simulation.tenant_id != tenant_id
                or simulation.workspace_id != workspace_id
                or simulation.project_id != project_id
            ):
                raise HTTPException(status_code=404, detail="Resource not found")
            if analysis_id is not None and simulation.analysis_id != analysis_id:
                raise HTTPException(status_code=404, detail="Resource not found")

            explanation_payload = {
                "version": EXPLAINABILITY_METADATA_VERSION,
                "entity_type": "SIMULATION",
                "scenario_type": str(simulation.scenario_type),
                "baseline_source": str(simulation.simulation_metadata.get("baseline_source", "") if simulation.simulation_metadata else ""),
                "reduction_percentage": str(simulation.reduction_percentage),
                "confidence_score": str(simulation.simulation_confidence_score),
                "metadata": simulation.simulation_metadata or {}
            }

        elif entity_type == ExplainabilityType.RECOMMENDATION.value:
            recommendation = self.db.query(AiRecommendation).filter(
                AiRecommendation.id == entity_id,
                AiRecommendation.is_deleted == False
            ).first()
            if not recommendation:
                raise HTTPException(status_code=404, detail="Resource not found")

            # Ownership Validation
            if (
                recommendation.tenant_id != tenant_id
                or recommendation.workspace_id != workspace_id
                or recommendation.project_id != project_id
            ):
                raise HTTPException(status_code=404, detail="Resource not found")
            if analysis_id is not None and recommendation.analysis_id != analysis_id:
                raise HTTPException(status_code=404, detail="Resource not found")

            # Recommendation Lineage Resolution
            evidence_list = []
            evidences = self.db.query(RecommendationEvidence).filter(
                RecommendationEvidence.recommendation_id == recommendation.id
            ).all()

            for ev in evidences:
                # Recommendation Evidence Ownership Validation
                if ev.entity_type == "ai_insight":
                    target_insight = self.db.query(AiInsight).filter(
                        AiInsight.id == ev.entity_id,
                        AiInsight.is_deleted == False
                    ).first()
                    if not target_insight:
                        raise HTTPException(status_code=404, detail="Resource not found")

                    if (
                        target_insight.tenant_id != tenant_id
                        or target_insight.workspace_id != workspace_id
                        or target_insight.project_id != project_id
                    ):
                        raise HTTPException(status_code=404, detail="Resource not found")
                
                evidence_list.append({
                    "entity_type": str(ev.entity_type),
                    "entity_id": str(ev.entity_id)
                })

            explanation_payload = {
                "version": EXPLAINABILITY_METADATA_VERSION,
                "entity_type": "RECOMMENDATION",
                "recommendation_type": str(recommendation.recommendation_type),
                "priority": str(recommendation.priority),
                "confidence_score": str(recommendation.recommendation_confidence_score),
                "evidence": evidence_list
            }

        # Create and persist a new explanation record
        explanation = AiExplainability(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            project_id=project_id,
            analysis_id=analysis_id,
            entity_type=entity_type,
            entity_id=entity_id,
            explanation_payload=explanation_payload,
            created_by=user_id
        )
        explanation = self.repo.create(explanation)

        # Audit Event Logging (with strict sanitization of payload)
        details_payload = {
            "entity_type": entity_type,
            "entity_id": str(entity_id)
        }
        log_activity(
            self.db,
            user_id=user_id,
            action="explanation_generated",
            tenant_id=tenant_id,
            details=json.dumps(details_payload)
        )

        return explanation

    def list_explanations(
        self,
        tenant_id: UUID,
        workspace_id: Optional[UUID] = None,
        project_id: Optional[UUID] = None,
        analysis_id: Optional[UUID] = None,
        entity_type: Optional[str] = None,
        entity_id: Optional[UUID] = None,
        limit: int = 10,
        offset: int = 0,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> List[AiExplainability]:
        return self.repo.list_explanations(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            project_id=project_id,
            analysis_id=analysis_id,
            entity_type=entity_type,
            entity_id=entity_id,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order
        )

    def count_explanations(
        self,
        tenant_id: UUID,
        workspace_id: Optional[UUID] = None,
        project_id: Optional[UUID] = None,
        analysis_id: Optional[UUID] = None,
        entity_type: Optional[str] = None,
        entity_id: Optional[UUID] = None
    ) -> int:
        return self.repo.count_explanations(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            project_id=project_id,
            analysis_id=analysis_id,
            entity_type=entity_type,
            entity_id=entity_id
        )
