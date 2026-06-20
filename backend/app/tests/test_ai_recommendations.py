import pytest
from fastapi.testclient import TestClient
from uuid import uuid4, UUID
from fastapi import HTTPException
import json

from app.main import app
from app.core.database import Base
from app.models.models import (
    User, Organization, Workspace, Project, UserRole, ProcessAnalysis, Dataset,
    AiInsight, AiRecommendation, RecommendationEvidence,
    RecommendationPriority, RecommendationType, AuditLog
)
from app.tests.test_ingestion import TestingSessionLocal, client, engine
from app.services.ai_recommendation_service import AiRecommendationService, RECOMMENDATION_METADATA_VERSION

@pytest.fixture(autouse=True)
def run_around_tests():
    # Clean tables before each test using the shared test_ingest engine
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield

def setup_tenant(email: str, org_name: str, role_name: str = "Admin"):
    # Create user
    signup_res = client.post("/api/auth/signup", json={"email": email, "password": "password"})
    assert signup_res.status_code == 201
    login_res = client.post("/api/auth/login", json={"email": email, "password": "password"})
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    db = TestingSessionLocal()
    user = db.query(User).filter(User.email == email).first()
    
    org = Organization(id=uuid4(), name=org_name)
    db.add(org)
    role = UserRole(user_id=user.id, organization_id=org.id, role=role_name)
    db.add(role)
    db.commit()
    
    workspace = Workspace(id=uuid4(), organization_id=org.id, name=f"{org_name} Workspace")
    db.add(workspace)
    db.commit()
    
    project = Project(id=uuid4(), workspace_id=workspace.id, name=f"{org_name} Project")
    db.add(project)
    db.commit()
    
    org_id = org.id
    workspace_id = workspace.id
    project_id = project.id
    user_id = user.id
    db.close()
    
    return headers, org_id, workspace_id, project_id, user_id

def test_hotspot_recommendation():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("hotspot@company.com", "Hotspot Tenant")
    db = TestingSessionLocal()
    
    # Seed a critical carbon hotspot insight
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        insight_type="carbon_hotspot",
        title="Baking furnace emissions",
        severity="CRITICAL",
        description="High emissions in baking furnace",
        confidence_score=95.0,
        status="ACTIVE",
        insight_metadata={}
    )
    db.add(insight)
    db.commit()
    
    service = AiRecommendationService(db)
    recs = service.generate_recommendations(org_id, workspace_id, project_id, None, user_id)
    assert len(recs) == 1
    rec = recs[0]
    
    assert rec.recommendation_type == RecommendationType.CARBON_HOTSPOT
    assert rec.title == "Reduce emissions in hotspot process"
    assert rec.priority == RecommendationPriority.CRITICAL
    assert rec.estimated_emission_reduction == 20.0
    assert rec.estimated_cost_reduction == 10.0
    assert rec.recommendation_confidence_score == 95.0
    db.close()

def test_bottleneck_recommendation():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("bottleneck@company.com", "Bottleneck Tenant")
    db = TestingSessionLocal()
    
    # Seed a high-severity process bottleneck insight
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        insight_type="process_bottleneck",
        title="QA validation bottleneck",
        severity="HIGH",
        description="Bottleneck in QA validation step",
        confidence_score=80.0,
        status="ACTIVE",
        insight_metadata={}
    )
    db.add(insight)
    db.commit()
    
    service = AiRecommendationService(db)
    recs = service.generate_recommendations(org_id, workspace_id, project_id, None, user_id)
    assert len(recs) == 1
    rec = recs[0]
    
    assert rec.recommendation_type == RecommendationType.PROCESS_BOTTLENECK
    assert rec.title == "Optimize bottleneck process stage"
    assert rec.priority == RecommendationPriority.HIGH
    assert rec.estimated_emission_reduction == 15.0
    assert rec.estimated_cost_reduction == 7.0
    assert rec.recommendation_confidence_score == 80.0
    db.close()

def test_conformance_recommendation():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("conformance@company.com", "Conformance Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        insight_type="conformance_risk",
        title="Skipping signatures",
        severity="MEDIUM",
        description="Skipping signature step",
        confidence_score=75.0,
        status="ACTIVE",
        insight_metadata={}
    )
    db.add(insight)
    db.commit()
    
    service = AiRecommendationService(db)
    recs = service.generate_recommendations(org_id, workspace_id, project_id, None, user_id)
    assert len(recs) == 1
    rec = recs[0]
    
    assert rec.recommendation_type == RecommendationType.CONFORMANCE_RISK
    assert rec.priority == RecommendationPriority.HIGH
    assert rec.estimated_emission_reduction == 15.0
    assert rec.estimated_cost_reduction == 7.0
    db.close()

def test_esg_recommendation():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("esg@company.com", "ESG Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        insight_type="esg_risk",
        title="Missing metrics",
        severity="LOW",
        description="Missing diversity metrics",
        confidence_score=60.0,
        status="ACTIVE",
        insight_metadata={}
    )
    db.add(insight)
    db.commit()
    
    service = AiRecommendationService(db)
    recs = service.generate_recommendations(org_id, workspace_id, project_id, None, user_id)
    assert len(recs) == 1
    rec = recs[0]
    
    assert rec.recommendation_type == RecommendationType.ESG_RISK
    assert rec.priority == RecommendationPriority.HIGH
    db.close()

def test_data_quality_recommendation():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("data@company.com", "Data Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        insight_type="data_quality_risk",
        title="Incorrect temperature logs",
        severity="LOW",
        description="Incorrect temperature logs",
        confidence_score=50.0,
        status="ACTIVE",
        insight_metadata={}
    )
    db.add(insight)
    db.commit()
    
    service = AiRecommendationService(db)
    recs = service.generate_recommendations(org_id, workspace_id, project_id, None, user_id)
    assert len(recs) == 1
    rec = recs[0]
    
    assert rec.recommendation_type == RecommendationType.DATA_QUALITY
    assert rec.priority == RecommendationPriority.MEDIUM
    assert rec.estimated_emission_reduction == 10.0
    assert rec.estimated_cost_reduction == 5.0
    db.close()

def test_priority_mapping():
    # Covers clamp values for LOW priority
    _, org_id, workspace_id, project_id, user_id = setup_tenant("priority@company.com", "Priority Tenant")
    db = TestingSessionLocal()
    
    rec = AiRecommendation(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        recommendation_type=RecommendationType.DATA_QUALITY,
        title="Sample",
        estimated_emission_reduction=5.0, # LOW -> 5%
        estimated_cost_reduction=2.0,     # LOW -> 2%
        priority=RecommendationPriority.LOW,
        status="ACTIVE",
        recommendation_confidence_score=70.0
    )
    db.add(rec)
    db.commit()
    assert rec.priority == "LOW"
    db.close()

def test_confidence_score_bounds():
    db = TestingSessionLocal()
    # Verifies ORM validation clamps score
    with pytest.raises(ValueError, match="recommendation_confidence_score must be between 0.0 and 100.0"):
        rec = AiRecommendation(
            tenant_id=uuid4(),
            workspace_id=uuid4(),
            project_id=uuid4(),
            recommendation_type="CARBON_HOTSPOT",
            title="Sample",
            estimated_emission_reduction=10.0,
            priority="HIGH",
            status="ACTIVE",
            recommendation_confidence_score=105.0
        )
    with pytest.raises(ValueError, match="recommendation_confidence_score must be between 0.0 and 100.0"):
        rec2 = AiRecommendation(
            tenant_id=uuid4(),
            workspace_id=uuid4(),
            project_id=uuid4(),
            recommendation_type="CARBON_HOTSPOT",
            title="Sample",
            estimated_emission_reduction=10.0,
            priority="HIGH",
            status="ACTIVE",
            recommendation_confidence_score=-5.0
        )
    db.close()

def test_recommendation_deduplication():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("dedup@company.com", "Dedup Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        insight_type="carbon_hotspot",
        title="High emissions in baking furnace",
        severity="CRITICAL",
        description="High emissions in baking furnace",
        confidence_score=95.0,
        status="ACTIVE",
        insight_metadata={}
    )
    db.add(insight)
    db.commit()
    
    service = AiRecommendationService(db)
    recs_1 = service.generate_recommendations(org_id, workspace_id, project_id, None, user_id)
    assert len(recs_1) == 1
    
    # Run second time - should return same recommendation, no new row created
    recs_2 = service.generate_recommendations(org_id, workspace_id, project_id, None, user_id)
    assert len(recs_2) == 1
    assert recs_1[0].id == recs_2[0].id
    
    # Verify only 1 recommendation exists in database
    count = db.query(AiRecommendation).filter(AiRecommendation.tenant_id == org_id).count()
    assert count == 1
    db.close()

def test_recommendation_tenant_isolation():
    _, org_a, ws_a, proj_a, user_a = setup_tenant("tenant_a@company.com", "Tenant A")
    _, org_b, ws_b, proj_b, user_b = setup_tenant("tenant_b@company.com", "Tenant B")
    
    db = TestingSessionLocal()
    # Create insight for tenant A
    insight_a = AiInsight(
        id=uuid4(),
        tenant_id=org_a,
        workspace_id=ws_a,
        project_id=proj_a,
        insight_type="carbon_hotspot",
        title="Tenant A insight",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight_a)
    db.commit()
    
    service = AiRecommendationService(db)
    # Generate on tenant B using project A -> should fail with 404 since it belongs to tenant A
    with pytest.raises(HTTPException) as exc:
        service.generate_recommendations(org_b, ws_b, proj_a, None, user_b)
    assert exc.value.status_code == 404
    
    db.close()

def test_recommendation_workspace_isolation():
    _, org_a, ws_a, proj_a, user_a = setup_tenant("isolation@company.com", "Isolation Tenant")
    db = TestingSessionLocal()
    
    # Create another workspace under same organization
    workspace_b = Workspace(id=uuid4(), organization_id=org_a, name="Workspace B")
    db.add(workspace_b)
    db.commit()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_a,
        workspace_id=ws_a,
        project_id=proj_a,
        insight_type="carbon_hotspot",
        title="Workspace insight",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()
    
    service = AiRecommendationService(db)
    # Generate using workspace B and project A -> ownership validation triggers 404
    with pytest.raises(HTTPException) as exc:
        service.generate_recommendations(org_a, workspace_b.id, proj_a, None, user_a)
    assert exc.value.status_code == 404
    db.close()

def test_recommendation_evidence_creation():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("evidence@company.com", "Evidence Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Furnace emissions",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()
    
    service = AiRecommendationService(db)
    recs = service.generate_recommendations(org_id, workspace_id, project_id, None, user_id)
    assert len(recs) == 1
    
    # Verify evidence created
    ev = db.query(RecommendationEvidence).filter(RecommendationEvidence.recommendation_id == recs[0].id).first()
    assert ev is not None
    assert ev.entity_type == "ai_insight"
    assert ev.entity_id == insight.id
    assert ev.evidence_payload["generated_from"] == "recommendation_engine"
    db.close()

def test_router_delegates_to_service():
    headers, org_id, workspace_id, project_id, user_id = setup_tenant("router@company.com", "Router Tenant")
    db = TestingSessionLocal()
    
    # Create dataset first
    dataset = Dataset(
        id=uuid4(),
        workspace_id=workspace_id,
        name="test_rec.csv",
        original_file_path="test_rec.csv",
        file_size=1000,
        status="ready"
    )
    db.add(dataset)
    db.commit()

    # Create analysis
    analysis = ProcessAnalysis(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        dataset_id=dataset.id,
        status="COMPLETED"
    )
    db.add(analysis)
    
    # Create matching insight
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=analysis.id,
        insight_type="carbon_hotspot",
        title="Router insight",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()
    
    analysis_id = analysis.id
    db.close()
    
    # Trigger generation via endpoint
    payload = {
        "workspace_id": str(workspace_id),
        "project_id": str(project_id),
        "analysis_id": str(analysis_id)
    }
    res = client.post("/api/v1/copilot/recommendations/generate", json=payload, headers=headers)
    assert res.status_code == 200
    assert res.json()["success"] is True
    assert len(res.json()["data"]) == 1
    assert res.json()["data"][0]["recommendation_type"] == "CARBON_HOTSPOT"
    
    # Test GET list with filters
    get_res = client.get(f"/api/v1/copilot/recommendations?workspace_id={workspace_id}&project_id={project_id}&analysis_id={analysis_id}&recommendation_type=CARBON_HOTSPOT", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["success"] is True
    assert len(get_res.json()["data"]) == 1
    
    # Confirm tenant_id parameter is ignored
    get_res_tenant = client.get(f"/api/v1/copilot/recommendations?tenant_id={org_id}", headers=headers)
    assert get_res_tenant.status_code == 200

def test_recommendation_metadata_version_present():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("version@company.com", "Version Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Version insight",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()
    
    service = AiRecommendationService(db)
    recs = service.generate_recommendations(org_id, workspace_id, project_id, None, user_id)
    
    assert recs[0].recommendation_metadata["recommendation_version"] == RECOMMENDATION_METADATA_VERSION
    assert recs[0].recommendation_metadata["source_insight_id"] == str(insight.id)
    db.close()

def test_recommendation_evidence_deduplication():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("evdedup@company.com", "EvDedup Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Ev dedup insight",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()
    
    service = AiRecommendationService(db)
    # First execution
    service.generate_recommendations(org_id, workspace_id, project_id, None, user_id)
    # Second execution
    service.generate_recommendations(org_id, workspace_id, project_id, None, user_id)
    
    # Count evidence links
    evidence_count = db.query(RecommendationEvidence).count()
    assert evidence_count == 1
    db.close()

def test_recommendation_requires_insight_ownership():
    # Setup Tenant A and B
    _, org_a, ws_a, proj_a, user_a = setup_tenant("a@company.com", "Tenant A")
    _, org_b, ws_b, proj_b, user_b = setup_tenant("b@company.com", "Tenant B")
    
    db = TestingSessionLocal()
    # Create an insight that belongs to Tenant A
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_a,
        workspace_id=ws_a,
        project_id=proj_a,
        insight_type="carbon_hotspot",
        title="Mismatched owner insight",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()
    
    service = AiRecommendationService(db)
    # Running generation on Tenant B using Project A (ownership mismatch) should fail with 404
    with pytest.raises(HTTPException) as exc:
        service.generate_recommendations(org_b, ws_b, proj_a, None, user_b)
    assert exc.value.status_code == 404
    
    # Verify no recommendation or evidence rows were created
    assert db.query(AiRecommendation).count() == 0
    assert db.query(RecommendationEvidence).count() == 0
    db.close()

def test_recommendation_evidence_ownership():
    _, org_a, ws_a, proj_a, user_a = setup_tenant("e1@company.com", "Tenant A")
    _, org_b, ws_b, proj_b, user_b = setup_tenant("e2@company.com", "Tenant B")
    
    db = TestingSessionLocal()
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_a,
        workspace_id=ws_a,
        project_id=proj_a,
        insight_type="carbon_hotspot",
        title="Evidence ownership insight",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()
    
    service = AiRecommendationService(db)
    with pytest.raises(HTTPException) as exc:
        service.generate_recommendations(org_b, ws_b, proj_a, None, user_b)
    assert exc.value.status_code == 404
    
    db.close()

def test_audit_payload_structure():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("audit@company.com", "Audit Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Audit payload insight",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()
    
    service = AiRecommendationService(db)
    recs = service.generate_recommendations(org_id, workspace_id, project_id, None, user_id)
    assert len(recs) == 1
    
    # Check audit log entries
    audit = db.query(AuditLog).filter(AuditLog.action == "recommendation_generated").first()
    assert audit is not None
    assert audit.tenant_id == org_id
    assert audit.user_id == user_id
    
    details = json.loads(audit.details)
    assert "recommendation_id" in details
    assert "recommendation_type" in details
    assert "priority" in details
    assert "source_insight_id" in details
    
    # Verify no emissions or cost values are present in the audit log details
    assert "emission" not in audit.details.lower()
    assert "cost" not in audit.details.lower()
    db.close()

def test_generate_no_insights():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("noinsights@company.com", "No Insights Tenant")
    db = TestingSessionLocal()
    
    service = AiRecommendationService(db)
    # Call generate where no insights exist -> should return [] cleanly
    recs = service.generate_recommendations(org_id, workspace_id, project_id, None, user_id)
    assert recs == []
    
    # Confirm absolutely no recommendation_generated audit logs were created
    assert db.query(AiRecommendation).count() == 0
    assert db.query(RecommendationEvidence).count() == 0
    assert db.query(AuditLog).filter(AuditLog.action == "recommendation_generated").count() == 0
    db.close()

def test_invalid_recommendation_type():
    db = TestingSessionLocal()
    with pytest.raises(ValueError, match="Invalid recommendation_type: INVALID_TYPE"):
        rec = AiRecommendation(
            tenant_id=uuid4(),
            workspace_id=uuid4(),
            project_id=uuid4(),
            recommendation_type="INVALID_TYPE",
            title="Sample",
            estimated_emission_reduction=10.0,
            priority="HIGH",
            status="ACTIVE",
            recommendation_confidence_score=80.0
        )
    db.close()

def test_generate_requires_analysis_ownership():
    headers, org_id, workspace_id, project_id, user_id = setup_tenant("aownership@company.com", "AOwnership Tenant")
    _, org_b, ws_b, proj_b, user_b = setup_tenant("bowner@company.com", "BOwner Tenant")
    
    db = TestingSessionLocal()
    # Create dataset first for Tenant B
    dataset_b = Dataset(
        id=uuid4(),
        workspace_id=ws_b,
        name="test_rec_b.csv",
        original_file_path="test_rec_b.csv",
        file_size=1000,
        status="ready"
    )
    db.add(dataset_b)
    db.commit()

    # Create analysis for Tenant B
    analysis_b = ProcessAnalysis(
        id=uuid4(),
        tenant_id=org_b,
        workspace_id=ws_b,
        project_id=proj_b,
        dataset_id=dataset_b.id,
        status="COMPLETED"
    )
    db.add(analysis_b)
    db.commit()
    analysis_b_id = analysis_b.id
    db.close()
    
    payload = {
        "workspace_id": str(workspace_id),
        "project_id": str(project_id),
        "analysis_id": str(analysis_b_id)
    }
    res = client.post("/api/v1/copilot/recommendations/generate", json=payload, headers=headers)
    assert res.status_code == 404

def test_generate_requires_workspace_membership():
    headers, org_id, workspace_id, project_id, user_id = setup_tenant("wsmship@company.com", "WSMship Tenant")
    _, org_b, ws_b, proj_b, user_b = setup_tenant("bws@company.com", "BWS Tenant")
    
    payload = {
        "workspace_id": str(ws_b),
        "project_id": str(project_id),
        "analysis_id": None
    }
    res = client.post("/api/v1/copilot/recommendations/generate", json=payload, headers=headers)
    assert res.status_code == 404
