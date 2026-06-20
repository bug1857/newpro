import pytest
from uuid import uuid4, UUID
from datetime import datetime

from app.main import app
from app.core.database import Base
from app.models.models import (
    User, Organization, Workspace, Project, UserRole, ProcessAnalysis,
    EmissionHotspot, ProcessBottleneck, ConformanceResult, EsgScore,
    AiInsight, InsightSeverity, Dataset
)
from app.tests.test_ingestion import TestingSessionLocal, client, engine
from app.services.ai_insight_service import AiInsightService

@pytest.fixture(autouse=True)
def run_around_tests():
    # Clean tables before each test using the shared test_ingest engine
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield

def setup_tenant_and_project(db, email="tenant@company.com", org_name="Tenant Corp"):
    signup_res = client.post("/api/auth/signup", json={"email": email, "password": "password"})
    assert signup_res.status_code == 201
    login_res = client.post("/api/auth/login", json={"email": email, "password": "password"})
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    user = db.query(User).filter(User.email == email).first()
    org = Organization(id=uuid4(), name=org_name)
    db.add(org)
    role = UserRole(user_id=user.id, organization_id=org.id, role="Admin")
    db.add(role)
    db.commit()

    workspace = Workspace(id=uuid4(), organization_id=org.id, name="Corporate WS")
    db.add(workspace)
    db.commit()

    project = Project(id=uuid4(), workspace_id=workspace.id, name="Project 1")
    db.add(project)
    db.commit()

    dataset = Dataset(
        id=uuid4(),
        workspace_id=workspace.id,
        name="log.csv",
        original_file_path="log.csv",
        file_size=1000,
        status="ready"
    )
    db.add(dataset)
    db.commit()

    analysis = ProcessAnalysis(
        id=uuid4(),
        tenant_id=org.id,
        workspace_id=workspace.id,
        project_id=project.id,
        dataset_id=dataset.id,
        status="completed"
    )
    db.add(analysis)
    db.commit()

    return org.id, workspace.id, project.id, analysis.id, user.id, headers

def test_hotspot_generation():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    # 1. Create a carbon hotspot exceeding configured threshold (e.g. 600 tCO2e is medium)
    hotspot = EmissionHotspot(
        id=uuid4(),
        analysis_id=analysis_id,
        tenant_id=tenant_id,
        workspace_id=workspace_id,
        project_id=project_id,
        activity_name="Verify Shipment",
        emissions=600.0,
        contribution_percentage=25.0,
        severity="medium"
    )
    db.add(hotspot)
    db.commit()

    # Generate insights
    service = AiInsightService(db)
    insights = service.generate_insights(tenant_id, workspace_id, project_id, analysis_id, user_id)

    assert len(insights) == 1
    insight = insights[0]
    assert insight.insight_type == "carbon_hotspot"
    assert insight.severity == InsightSeverity.MEDIUM
    assert insight.source_entity == "emission_hotspot"
    assert insight.source_reference == str(hotspot.id)
    db.close()

def test_bottleneck_generation():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    # Wait time: 30 hours = 108000.0 seconds (exceeds 24 hours threshold)
    bottleneck = ProcessBottleneck(
        id=uuid4(),
        analysis_id=analysis_id,
        tenant_id=tenant_id,
        workspace_id=workspace_id,
        project_id=project_id,
        activity_name="Approve Request",
        average_wait_time=108000.0,
        occurrence_count=50
    )
    db.add(bottleneck)
    db.commit()

    service = AiInsightService(db)
    insights = service.generate_insights(tenant_id, workspace_id, project_id, analysis_id, user_id)

    assert len(insights) == 1
    assert insights[0].insight_type == "process_bottleneck"
    assert insights[0].severity == InsightSeverity.LOW # 30 hours is between 24 and 36, so LOW
    db.close()

def test_esg_risk_generation():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    # EsgScore: environmental score is 40 (threshold is 50)
    profile_id = uuid4() # Dummy profile id
    esg_score = EsgScore(
        id=uuid4(),
        tenant_id=tenant_id,
        workspace_id=workspace_id,
        period="2026",
        scoring_profile_id=profile_id,
        overall_score=60.0,
        environmental_score=40.0,
        social_score=80.0,
        governance_score=75.0,
        completeness_score=90.0,
        is_deleted=False
    )
    db.add(esg_score)
    db.commit()

    service = AiInsightService(db)
    insights = service.generate_insights(tenant_id, workspace_id, project_id, analysis_id, user_id)

    # Assert esg_risk generated for environmental score
    assert len(insights) == 1
    assert insights[0].insight_type == "esg_risk"
    assert insights[0].severity == InsightSeverity.MEDIUM # 40 is >= 35 and < 45, so MEDIUM
    assert "Environmental" in insights[0].title
    db.close()

def test_data_quality_generation():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    # completeness_score is 75 (threshold is 80)
    profile_id = uuid4()
    esg_score = EsgScore(
        id=uuid4(),
        tenant_id=tenant_id,
        workspace_id=workspace_id,
        period="2026",
        scoring_profile_id=profile_id,
        overall_score=75.0,
        environmental_score=85.0,
        social_score=80.0,
        governance_score=75.0,
        completeness_score=75.0,
        is_deleted=False
    )
    db.add(esg_score)
    db.commit()

    service = AiInsightService(db)
    insights = service.generate_insights(tenant_id, workspace_id, project_id, analysis_id, user_id)

    assert len(insights) == 1
    assert insights[0].insight_type == "data_quality_risk"
    assert insights[0].severity == InsightSeverity.MEDIUM # 75 is >= 70 and < 80, so MEDIUM
    db.close()

def test_deduplication():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    # 1. Hotspot exceeding threshold
    hotspot = EmissionHotspot(
        id=uuid4(),
        analysis_id=analysis_id,
        tenant_id=tenant_id,
        workspace_id=workspace_id,
        project_id=project_id,
        activity_name="Verify Shipment",
        emissions=600.0,
        contribution_percentage=25.0,
        severity="medium"
    )
    db.add(hotspot)
    db.commit()

    service = AiInsightService(db)
    # Generate first time
    insights_1 = service.generate_insights(tenant_id, workspace_id, project_id, analysis_id, user_id)
    assert len(insights_1) == 1

    # Generate second time
    insights_2 = service.generate_insights(tenant_id, workspace_id, project_id, analysis_id, user_id)
    assert len(insights_2) == 0 # Deduplication blocks the duplicate

    # Verify database counts
    db_count = db.query(AiInsight).filter(AiInsight.tenant_id == tenant_id, AiInsight.is_deleted == False).count()
    db.close()
    assert db_count == 1

def test_tenant_isolation():
    db = TestingSessionLocal()
    # Tenant A
    tenant_a, ws_a, proj_a, analysis_a, user_a, headers_a = setup_tenant_and_project(db, "tenant_a@company.com", "Tenant A")
    # Tenant B
    tenant_b, ws_b, proj_b, analysis_b, user_b, headers_b = setup_tenant_and_project(db, "tenant_b@company.com", "Tenant B")

    # Create hotspot for Tenant B
    hotspot_b = EmissionHotspot(
        id=uuid4(),
        analysis_id=analysis_b,
        tenant_id=tenant_b,
        workspace_id=ws_b,
        project_id=proj_b,
        activity_name="Verify Shipment",
        emissions=600.0,
        contribution_percentage=25.0,
        severity="medium"
    )
    db.add(hotspot_b)
    db.commit()

    # Try to list Tenant B insights as Tenant A
    res = client.get(f"/api/v1/copilot/insights?tenant_id={tenant_b}&analysis_id={analysis_b}", headers=headers_a)
    # Anti-enumeration response: Resource not found/Unauthorized
    assert res.status_code == 404

    # Trigger generation for Tenant B
    service = AiInsightService(db)
    service.generate_insights(tenant_b, ws_b, proj_b, analysis_b, user_b)

    # Query Tenant B insights as Tenant B (200 OK)
    res_b = client.get(f"/api/v1/copilot/insights?tenant_id={tenant_b}&analysis_id={analysis_b}", headers=headers_b)
    assert res_b.status_code == 200
    assert len(res_b.json()["data"]) == 1
    db.close()

def test_confidence_score_ranges():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    hotspot = EmissionHotspot(
        id=uuid4(),
        analysis_id=analysis_id,
        tenant_id=tenant_id,
        workspace_id=workspace_id,
        project_id=project_id,
        activity_name="Verify Shipment",
        emissions=600.0,
        contribution_percentage=25.0,
        severity="medium"
    )
    db.add(hotspot)
    db.commit()

    service = AiInsightService(db)
    insights = service.generate_insights(tenant_id, workspace_id, project_id, analysis_id, user_id)

    assert len(insights) == 1
    score = insights[0].confidence_score
    assert 0.0 <= score <= 100.0
    db.close()

def test_insight_metadata_persistence():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    hotspot = EmissionHotspot(
        id=uuid4(),
        analysis_id=analysis_id,
        tenant_id=tenant_id,
        workspace_id=workspace_id,
        project_id=project_id,
        activity_name="Verify Shipment",
        emissions=600.0,
        contribution_percentage=25.0,
        severity="medium"
    )
    db.add(hotspot)
    db.commit()

    service = AiInsightService(db)
    insights = service.generate_insights(tenant_id, workspace_id, project_id, analysis_id, user_id)
    
    # Query database directly
    db_insight = db.query(AiInsight).filter(AiInsight.id == insights[0].id).first()
    assert db_insight.insight_metadata is not None
    assert db_insight.insight_metadata["rule"] == "carbon_hotspot"
    assert db_insight.insight_metadata["observed"] == 600.0
    assert db_insight.insight_metadata["threshold"] == 500.0

    # Query API
    res = client.get(f"/api/v1/copilot/insights?tenant_id={tenant_id}&analysis_id={analysis_id}", headers=headers)
    assert res.status_code == 200
    insight_data = res.json()["data"][0]
    assert insight_data["insight_metadata"] is not None
    assert insight_data["insight_metadata"]["rule"] == "carbon_hotspot"
    db.close()

def test_sorting_whitelist():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)
    db.close()

    # Call with invalid sort field: description (not whitelisted)
    res = client.get(
        f"/api/v1/copilot/insights?tenant_id={tenant_id}&sort_by=description&sort_order=asc",
        headers=headers
    )
    assert res.status_code == 200
    # It should fall back safely and return paginated wrapper
    assert res.json()["success"] is True
