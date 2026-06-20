from uuid import UUID
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.models.models import (
    AiInsight, EmissionHotspot, ProcessBottleneck, ConformanceResult,
    EsgScore, UserRole, InsightSeverity
)
from app.repositories.ai_insight_repository import AiInsightRepository
from app.core.audit import log_activity
from app.core.config import settings

class AiInsightService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = AiInsightRepository(db)

    def generate_insights(
        self,
        tenant_id: UUID,
        workspace_id: UUID,
        project_id: UUID,
        analysis_id: UUID,
        user_id: Optional[UUID] = None
    ) -> List[AiInsight]:
        generated_insights = []
        thresholds = settings.INSIGHT_THRESHOLDS

        # -------------------------------------------------------------
        # Rule 1 — Carbon Hotspots
        # -------------------------------------------------------------
        hotspots = self.db.query(EmissionHotspot).filter(
            EmissionHotspot.analysis_id == analysis_id,
            EmissionHotspot.tenant_id == tenant_id
        ).all()

        for hotspot in hotspots:
            emissions = hotspot.emissions
            low_threshold = thresholds["carbon_hotspot"]["low"]
            if emissions > low_threshold:
                # Severity determination
                if emissions >= thresholds["carbon_hotspot"]["critical"]:
                    severity = InsightSeverity.CRITICAL
                    matched_threshold = thresholds["carbon_hotspot"]["critical"]
                elif emissions >= thresholds["carbon_hotspot"]["high"]:
                    severity = InsightSeverity.HIGH
                    matched_threshold = thresholds["carbon_hotspot"]["high"]
                elif emissions >= thresholds["carbon_hotspot"]["medium"]:
                    severity = InsightSeverity.MEDIUM
                    matched_threshold = thresholds["carbon_hotspot"]["medium"]
                else:
                    severity = InsightSeverity.LOW
                    matched_threshold = low_threshold

                # Deduplication check
                existing = self.repo.find_existing_insight(
                    tenant_id=tenant_id,
                    analysis_id=analysis_id,
                    insight_type="carbon_hotspot",
                    source_reference=str(hotspot.id)
                )
                if not existing:
                    insight = AiInsight(
                        tenant_id=tenant_id,
                        workspace_id=workspace_id,
                        project_id=project_id,
                        analysis_id=analysis_id,
                        insight_type="carbon_hotspot",
                        title=f"High Carbon Hotspot: {hotspot.activity_name}",
                        description=f"Emissions for activity '{hotspot.activity_name}' reached {emissions} tCO2e, exceeding threshold of {matched_threshold} tCO2e.",
                        severity=severity,
                        confidence_score=90.0,
                        source_entity="emission_hotspot",
                        source_reference=str(hotspot.id),
                        insight_metadata={
                            "metric": "emissions_kg",
                            "observed": emissions,
                            "threshold": matched_threshold,
                            "rule": "carbon_hotspot"
                        },
                        status="active",
                        is_deleted=False
                    )
                    self.repo.create(insight)
                    generated_insights.append(insight)

        # -------------------------------------------------------------
        # Rule 2 — Process Bottlenecks
        # -------------------------------------------------------------
        bottlenecks = self.db.query(ProcessBottleneck).filter(
            ProcessBottleneck.analysis_id == analysis_id,
            ProcessBottleneck.tenant_id == tenant_id
        ).all()

        for bottleneck in bottlenecks:
            # Convert average wait time to hours
            wait_hours = bottleneck.average_wait_time / 3600.0
            bottleneck_threshold = thresholds["bottleneck_hours"]

            if wait_hours > bottleneck_threshold:
                # Severity determination
                if wait_hours >= bottleneck_threshold * 4.0:
                    severity = InsightSeverity.CRITICAL
                elif wait_hours >= bottleneck_threshold * 2.0:
                    severity = InsightSeverity.HIGH
                elif wait_hours >= bottleneck_threshold * 1.5:
                    severity = InsightSeverity.MEDIUM
                else:
                    severity = InsightSeverity.LOW

                existing = self.repo.find_existing_insight(
                    tenant_id=tenant_id,
                    analysis_id=analysis_id,
                    insight_type="process_bottleneck",
                    source_reference=str(bottleneck.id)
                )
                if not existing:
                    insight = AiInsight(
                        tenant_id=tenant_id,
                        workspace_id=workspace_id,
                        project_id=project_id,
                        analysis_id=analysis_id,
                        insight_type="process_bottleneck",
                        title=f"Process Bottleneck: {bottleneck.activity_name}",
                        description=f"Average wait time for activity '{bottleneck.activity_name}' is {wait_hours:.2f} hours, exceeding threshold of {bottleneck_threshold} hours.",
                        severity=severity,
                        confidence_score=85.0,
                        source_entity="process_bottleneck",
                        source_reference=str(bottleneck.id),
                        insight_metadata={
                            "metric": "wait_hours",
                            "observed": wait_hours,
                            "threshold": bottleneck_threshold,
                            "rule": "process_bottleneck"
                        },
                        status="active",
                        is_deleted=False
                    )
                    self.repo.create(insight)
                    generated_insights.append(insight)

        # -------------------------------------------------------------
        # Rule 3 — Conformance Risk
        # -------------------------------------------------------------
        conformance_results = self.db.query(ConformanceResult).filter(
            ConformanceResult.analysis_id == analysis_id,
            ConformanceResult.tenant_id == tenant_id
        ).all()

        for result in conformance_results:
            diag_count = result.diagnostic_trace_count
            non_conf_count = result.non_conforming_trace_count
            
            if diag_count and diag_count > 0:
                violation_rate = non_conf_count / diag_count
            else:
                violation_rate = 1.0 - result.fitness_score

            conformance_threshold = thresholds["conformance_rate"]

            if violation_rate > conformance_threshold:
                # Severity determination
                if violation_rate >= 0.50:
                    severity = InsightSeverity.CRITICAL
                elif violation_rate >= 0.30:
                    severity = InsightSeverity.HIGH
                elif violation_rate >= 0.20:
                    severity = InsightSeverity.MEDIUM
                else:
                    severity = InsightSeverity.LOW

                existing = self.repo.find_existing_insight(
                    tenant_id=tenant_id,
                    analysis_id=analysis_id,
                    insight_type="conformance_risk",
                    source_reference=str(result.id)
                )
                if not existing:
                    insight = AiInsight(
                        tenant_id=tenant_id,
                        workspace_id=workspace_id,
                        project_id=project_id,
                        analysis_id=analysis_id,
                        insight_type="conformance_risk",
                        title="High Conformance Violation Rate",
                        description=f"Conformance violation rate is {violation_rate * 100:.1f}%, exceeding threshold of {conformance_threshold * 100:.1f}%.",
                        severity=severity,
                        confidence_score=95.0,
                        source_entity="conformance_result",
                        source_reference=str(result.id),
                        insight_metadata={
                            "metric": "violation_rate",
                            "observed": violation_rate,
                            "threshold": conformance_threshold,
                            "rule": "conformance_risk"
                        },
                        status="active",
                        is_deleted=False
                    )
                    self.repo.create(insight)
                    generated_insights.append(insight)

        # -------------------------------------------------------------
        # Rule 4 & Rule 5 — ESG Risk & Data Quality Risk
        # -------------------------------------------------------------
        # Fetch the latest active ESG score for the workspace
        esg_score = self.db.query(EsgScore).filter(
            EsgScore.workspace_id == workspace_id,
            EsgScore.tenant_id == tenant_id,
            EsgScore.is_deleted == False
        ).order_by(EsgScore.calculated_at.desc()).first()

        if esg_score:
            esg_threshold = thresholds["esg_score"]
            
            # Check Environmental, Social, and Governance categories
            categories = [
                ("Environmental", esg_score.environmental_score, "environmental_score"),
                ("Social", esg_score.social_score, "social_score"),
                ("Governance", esg_score.governance_score, "governance_score")
            ]

            for cat_name, score, metric_name in categories:
                if score < esg_threshold:
                    if score < 20.0:
                        severity = InsightSeverity.CRITICAL
                    elif score < 35.0:
                        severity = InsightSeverity.HIGH
                    elif score < 45.0:
                        severity = InsightSeverity.MEDIUM
                    else:
                        severity = InsightSeverity.LOW

                    ref = f"{esg_score.id}:{cat_name.lower()}"
                    existing = self.repo.find_existing_insight(
                        tenant_id=tenant_id,
                        analysis_id=analysis_id,
                        insight_type="esg_risk",
                        source_reference=ref
                    )
                    if not existing:
                        insight = AiInsight(
                            tenant_id=tenant_id,
                            workspace_id=workspace_id,
                            project_id=project_id,
                            analysis_id=analysis_id,
                            insight_type="esg_risk",
                            title=f"Low ESG {cat_name} Score",
                            description=f"{cat_name} ESG score of {score} fell below threshold of {esg_threshold}.",
                            severity=severity,
                            confidence_score=90.0,
                            source_entity="esg_score",
                            source_reference=ref,
                            insight_metadata={
                                "metric": metric_name,
                                "observed": score,
                                "threshold": esg_threshold,
                                "rule": "esg_risk"
                            },
                            status="active",
                            is_deleted=False
                        )
                        self.repo.create(insight)
                        generated_insights.append(insight)

            # Rule 5 — Data Quality Completeness Score Risk
            completeness_threshold = thresholds["completeness_score"]
            if esg_score.completeness_score < completeness_threshold:
                c_score = esg_score.completeness_score
                if c_score < 40.0:
                    severity = InsightSeverity.CRITICAL
                elif c_score < 60.0:
                    severity = InsightSeverity.HIGH
                elif c_score < 80.0:
                    severity = InsightSeverity.MEDIUM
                else:
                    severity = InsightSeverity.LOW

                ref = f"{esg_score.id}:completeness"
                existing = self.repo.find_existing_insight(
                    tenant_id=tenant_id,
                    analysis_id=analysis_id,
                    insight_type="data_quality_risk",
                    source_reference=ref
                )
                if not existing:
                    insight = AiInsight(
                        tenant_id=tenant_id,
                        workspace_id=workspace_id,
                        project_id=project_id,
                        analysis_id=analysis_id,
                        insight_type="data_quality_risk",
                        title="Low ESG Data Completeness",
                        description=f"ESG completeness score of {c_score}% is below configured threshold of {completeness_threshold}%.",
                        severity=severity,
                        confidence_score=90.0,
                        source_entity="esg_score",
                        source_reference=ref,
                        insight_metadata={
                            "metric": "completeness_score",
                            "observed": c_score,
                            "threshold": completeness_threshold,
                            "rule": "data_quality_risk"
                        },
                        status="active",
                        is_deleted=False
                    )
                    self.repo.create(insight)
                    generated_insights.append(insight)

        # -------------------------------------------------------------
        # Audit Trail Logging
        # -------------------------------------------------------------
        if not user_id:
            # Fallback user context check to comply with database FK requirements
            ur = self.db.query(UserRole).filter(UserRole.organization_id == tenant_id).first()
            if ur:
                user_id = ur.user_id

        if user_id and generated_insights:
            log_activity(
                self.db,
                user_id,
                "insight_generated",
                tenant_id,
                f"Generated {len(generated_insights)} AI Insights for analysis {analysis_id}"
            )

        return generated_insights

    def retrieve_insights(self, analysis_id: UUID, tenant_id: UUID) -> List[AiInsight]:
        return self.repo.list_by_analysis(analysis_id, tenant_id)
