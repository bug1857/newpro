import pytest
from fastapi.testclient import TestClient
from uuid import uuid4, UUID
from fastapi import HTTPException
import json

from app.main import app
from app.core.database import Base
from app.models.models import (
    User, Organization, Workspace, Project, UserRole, ProcessAnalysis, Dataset,
    AiInsight, CarbonForecast, ScenarioSimulation, AiRecommendation, RecommendationEvidence,
    AiExplainability, ExplainabilityType, AuditLog
)
from app.tests.test_ingestion import TestingSessionLocal, client, engine
from app.services.ai_explainability_service import AiExplainabilityService, EXPLAINABILITY_METADATA_VERSION

@pytest.fixture(autouse=True)
def run_around_tests():
    # Clean tables before each test using the shared test_ingest engine
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield

def setup_tenant(email: str, org_name: str, role_name: str = "Admin"):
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

def test_insight_explanation():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("insight@company.com", "Insight Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Baking furnace emissions",
        severity="CRITICAL",
        description="High emissions in baking furnace",
        confidence_score=95.0,
        status="ACTIVE",
        insight_metadata={"activity": "Baking"}
    )
    db.add(insight)
    db.commit()
    
    service = AiExplainabilityService(db)
    exp = service.generate_explanation(org_id, workspace_id, project_id, None, "INSIGHT", insight.id, user_id)
    
    assert exp.entity_type == "INSIGHT"
    assert exp.entity_id == insight.id
    assert exp.explanation_payload["version"] == EXPLAINABILITY_METADATA_VERSION
    assert exp.explanation_payload["insight_type"] == "carbon_hotspot"
    assert exp.explanation_payload["severity"] == "CRITICAL"
    assert exp.explanation_payload["confidence_score"] == "95.0"
    assert exp.explanation_payload["metadata"] == {"activity": "Baking"}
    db.close()

def test_forecast_explanation():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("forecast@company.com", "Forecast Tenant")
    db = TestingSessionLocal()
    
    forecast = CarbonForecast(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        forecast_period="2027-Q1",
        forecast_method="LINEAR_TREND",
        predicted_emissions=500.0,
        lower_bound=450.0,
        upper_bound=550.0,
        forecast_confidence_score=80.0
    )
    db.add(forecast)
    db.commit()
    
    service = AiExplainabilityService(db)
    exp = service.generate_explanation(org_id, workspace_id, project_id, None, "FORECAST", forecast.id, user_id)
    
    assert exp.entity_type == "FORECAST"
    assert exp.entity_id == forecast.id
    assert exp.explanation_payload["forecast_method"] == "LINEAR_TREND"
    assert exp.explanation_payload["forecast_period"] == "2027-Q1"
    assert exp.explanation_payload["predicted_emissions"] == "500.0"
    assert exp.explanation_payload["confidence_score"] == "80.0"
    db.close()

def test_simulation_explanation():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("simulation@company.com", "Simulation Tenant")
    db = TestingSessionLocal()
    
    simulation = ScenarioSimulation(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        scenario_name="Decarbonization",
        scenario_type="EMISSION_REDUCTION",
        reduction_percentage=25.0,
        simulated_emissions=375.0,
        emission_reduction=125.0,
        simulation_confidence_score=75.0,
        baseline_emissions=500.0,
        input_parameters={},
        simulation_metadata={"baseline_source": "historical"}
    )
    db.add(simulation)
    db.commit()
    
    service = AiExplainabilityService(db)
    exp = service.generate_explanation(org_id, workspace_id, project_id, None, "SIMULATION", simulation.id, user_id)
    
    assert exp.entity_type == "SIMULATION"
    assert exp.entity_id == simulation.id
    assert exp.explanation_payload["scenario_type"] == "EMISSION_REDUCTION"
    assert exp.explanation_payload["baseline_source"] == "historical"
    assert exp.explanation_payload["reduction_percentage"] == "25.0"
    assert exp.explanation_payload["confidence_score"] == "75.0"
    assert exp.explanation_payload["metadata"] == {"baseline_source": "historical"}
    db.close()

def test_recommendation_explanation():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("rec@company.com", "Rec Tenant")
    db = TestingSessionLocal()
    
    # Create target insight, recommendation and evidence link
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Furnace",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()

    recommendation = AiRecommendation(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        recommendation_type="CARBON_HOTSPOT",
        title="Reduce emissions",
        estimated_emission_reduction=20.0,
        priority="CRITICAL",
        status="ACTIVE",
        recommendation_confidence_score=90.0
    )
    db.add(recommendation)
    db.commit()

    evidence = RecommendationEvidence(
        id=uuid4(),
        recommendation_id=recommendation.id,
        entity_type="ai_insight",
        entity_id=insight.id
    )
    db.add(evidence)
    db.commit()
    
    service = AiExplainabilityService(db)
    exp = service.generate_explanation(org_id, workspace_id, project_id, None, "RECOMMENDATION", recommendation.id, user_id)
    
    assert exp.entity_type == "RECOMMENDATION"
    assert exp.entity_id == recommendation.id
    assert exp.explanation_payload["recommendation_type"] == "CARBON_HOTSPOT"
    assert exp.explanation_payload["priority"] == "CRITICAL"
    assert exp.explanation_payload["confidence_score"] == "90.0"
    
    # Lineage verification
    assert len(exp.explanation_payload["evidence"]) == 1
    assert exp.explanation_payload["evidence"][0]["entity_type"] == "ai_insight"
    assert exp.explanation_payload["evidence"][0]["entity_id"] == str(insight.id)
    db.close()

def test_explanation_tenant_isolation():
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
    
    service = AiExplainabilityService(db)
    # Generate on tenant B using project A's entity -> should fail with 404
    with pytest.raises(HTTPException) as exc:
        service.generate_explanation(org_b, ws_b, proj_b, None, "INSIGHT", insight_a.id, user_b)
    assert exc.value.status_code == 404
    db.close()

def test_explanation_workspace_isolation():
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
    
    service = AiExplainabilityService(db)
    # Generate using workspace B and project A's entity -> ownership validation triggers 404
    with pytest.raises(HTTPException) as exc:
        service.generate_explanation(org_a, workspace_b.id, proj_a, None, "INSIGHT", insight.id, user_a)
    assert exc.value.status_code == 404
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
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        insight_type="carbon_hotspot",
        title="AOwnership insight",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()
    
    insight_id = insight.id
    analysis_b_id = analysis_b.id
    db.close()
    
    # Attempt to generate explanation for Tenant A using Tenant B's analysis ID
    payload = {
        "workspace_id": str(workspace_id),
        "project_id": str(project_id),
        "analysis_id": str(analysis_b_id),
        "entity_type": "INSIGHT",
        "entity_id": str(insight_id)
    }
    res = client.post("/api/v1/copilot/explanations/generate", json=payload, headers=headers)
    assert res.status_code == 404

def test_recommendation_lineage():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("lineage@company.com", "Lineage Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Baking",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    recommendation = AiRecommendation(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        recommendation_type="CARBON_HOTSPOT",
        title="Reduce emissions",
        estimated_emission_reduction=20.0,
        priority="CRITICAL",
        status="ACTIVE",
        recommendation_confidence_score=90.0
    )
    db.add(recommendation)
    db.commit()

    evidence = RecommendationEvidence(
        id=uuid4(),
        recommendation_id=recommendation.id,
        entity_type="ai_insight",
        entity_id=insight.id
    )
    db.add(evidence)
    db.commit()
    
    service = AiExplainabilityService(db)
    exp = service.generate_explanation(org_id, workspace_id, project_id, None, "RECOMMENDATION", recommendation.id, user_id)
    assert len(exp.explanation_payload["evidence"]) == 1
    assert exp.explanation_payload["evidence"][0]["entity_id"] == str(insight.id)
    db.close()

def test_explanation_version_present():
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
    
    service = AiExplainabilityService(db)
    exp = service.generate_explanation(org_id, workspace_id, project_id, None, "INSIGHT", insight.id, user_id)
    
    assert exp.explanation_payload["version"] == EXPLAINABILITY_METADATA_VERSION
    db.close()

def test_router_delegates_to_service():
    headers, org_id, workspace_id, project_id, user_id = setup_tenant("router@company.com", "Router Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Router insight",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    insight_id = insight.id
    db.commit()
    db.close()
    
    payload = {
        "workspace_id": str(workspace_id),
        "project_id": str(project_id),
        "entity_type": "INSIGHT",
        "entity_id": str(insight_id)
    }
    res = client.post("/api/v1/copilot/explanations/generate", json=payload, headers=headers)
    assert res.status_code == 200
    assert res.json()["success"] is True
    assert len(res.json()["data"]) == 1
    assert res.json()["data"][0]["entity_type"] == "INSIGHT"
    
    # Test GET list with filters
    get_res = client.get(f"/api/v1/copilot/explanations?workspace_id={workspace_id}&project_id={project_id}&entity_type=INSIGHT&entity_id={insight_id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["success"] is True
    assert len(get_res.json()["data"]) == 1

def test_explanation_append_only():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("append@company.com", "Append Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Append insight",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()
    
    service = AiExplainabilityService(db)
    exp1 = service.generate_explanation(org_id, workspace_id, project_id, None, "INSIGHT", insight.id, user_id)
    exp2 = service.generate_explanation(org_id, workspace_id, project_id, None, "INSIGHT", insight.id, user_id)
    
    assert exp1.id != exp2.id
    # Assert database contains both explanation records
    count = db.query(AiExplainability).count()
    assert count == 2
    db.close()

def test_explanation_requires_entity_ownership():
    _, org_a, ws_a, proj_a, user_a = setup_tenant("ea@company.com", "Tenant A")
    _, org_b, ws_b, proj_b, user_b = setup_tenant("eb@company.com", "Tenant B")
    
    db = TestingSessionLocal()
    # Entity on A
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_a,
        workspace_id=ws_a,
        project_id=proj_a,
        insight_type="carbon_hotspot",
        title="Mismatched insight",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()
    
    service = AiExplainabilityService(db)
    # Requesting explanation for Tenant B using Tenant A's entity should throw 404
    with pytest.raises(HTTPException) as exc:
        service.generate_explanation(org_b, ws_b, proj_b, None, "INSIGHT", insight.id, user_b)
    assert exc.value.status_code == 404
    
    # Verify no explanation row created and no audit log generated for explanations
    assert db.query(AiExplainability).count() == 0
    assert db.query(AuditLog).filter(AuditLog.action == "explanation_generated").count() == 0
    db.close()

# Hardening & Enterprise Requirements Validation
def test_invalid_explainability_type():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("invalidtype@company.com", "Invalid Type Tenant")
    db = TestingSessionLocal()
    
    # 1. SQLAlchemy validations decorator testing
    with pytest.raises(ValueError, match="Invalid entity_type: INVALID_TYPE"):
        exp = AiExplainability(
            tenant_id=org_id,
            workspace_id=workspace_id,
            project_id=project_id,
            entity_type="INVALID_TYPE",
            entity_id=uuid4()
        )

    # 2. Service level validation testing
    service = AiExplainabilityService(db)
    with pytest.raises(HTTPException) as exc:
        service.generate_explanation(org_id, workspace_id, project_id, None, "INVALID_TYPE", uuid4(), user_id)
    assert exc.value.status_code == 400
    assert "Invalid entity type" in exc.value.detail

    # 3. Pydantic schema validation testing via router POST
    headers, org_id, workspace_id, project_id, user_id = setup_tenant("invalidrouter@company.com", "Invalid Router Tenant")
    payload = {
        "workspace_id": str(workspace_id),
        "project_id": str(project_id),
        "entity_type": "INVALID_TYPE",
        "entity_id": str(uuid4())
    }
    res = client.post("/api/v1/copilot/explanations/generate", json=payload, headers=headers)
    assert res.status_code == 422 # Pydantic ValidationError
    db.close()

def test_explainability_evidence_ownership():
    # Setup Tenant A and B
    _, org_a, ws_a, proj_a, user_a = setup_tenant("ea1@company.com", "Tenant A")
    _, org_b, ws_b, proj_b, user_b = setup_tenant("eb1@company.com", "Tenant B")
    
    db = TestingSessionLocal()
    # Create target insight on Tenant B
    insight_b = AiInsight(
        id=uuid4(),
        tenant_id=org_b,
        workspace_id=ws_b,
        project_id=proj_b,
        insight_type="carbon_hotspot",
        title="Tenant B insight",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight_b)
    
    # Create recommendation on Tenant A
    recommendation_a = AiRecommendation(
        id=uuid4(),
        tenant_id=org_a,
        workspace_id=ws_a,
        project_id=proj_a,
        recommendation_type="CARBON_HOTSPOT",
        title="Reduce emissions",
        estimated_emission_reduction=20.0,
        priority="CRITICAL",
        status="ACTIVE",
        recommendation_confidence_score=90.0
    )
    db.add(recommendation_a)
    db.commit()

    # Link Tenant B's insight to Tenant A's recommendation as evidence (cross-tenant leakage)
    evidence = RecommendationEvidence(
        id=uuid4(),
        recommendation_id=recommendation_a.id,
        entity_type="ai_insight",
        entity_id=insight_b.id
    )
    db.add(evidence)
    db.commit()

    service = AiExplainabilityService(db)
    # Explaining Tenant A's recommendation should fail with HTTP 404 because evidence insight belongs to Tenant B
    with pytest.raises(HTTPException) as exc:
        service.generate_explanation(org_a, ws_a, proj_a, None, "RECOMMENDATION", recommendation_a.id, user_a)
    assert exc.value.status_code == 404
    db.close()

def test_explainability_metadata_version_present():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("metaversion@company.com", "Meta Version Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Version testing",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()
    
    service = AiExplainabilityService(db)
    exp = service.generate_explanation(org_id, workspace_id, project_id, None, "INSIGHT", insight.id, user_id)
    
    assert exp.explanation_payload["version"] == EXPLAINABILITY_METADATA_VERSION
    db.close()

def test_audit_payload_structure():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("auditpayload@company.com", "Audit Payload Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Audit test",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()
    
    service = AiExplainabilityService(db)
    exp = service.generate_explanation(org_id, workspace_id, project_id, None, "INSIGHT", insight.id, user_id)
    
    # Retrieve audit log
    audit = db.query(AuditLog).filter(AuditLog.action == "explanation_generated").first()
    assert audit is not None
    
    details = json.loads(audit.details)
    assert details == {
        "entity_type": "INSIGHT",
        "entity_id": str(insight.id)
    }
    
    # Assert absolutely no emissions, cost, forecast, simulation, or metadata values are in audit details
    details_str = audit.details.lower()
    for forbidden in ["emission", "cost", "forecast", "simulation", "metadata", "financial"]:
        assert forbidden not in details_str
    db.close()

def test_recommendation_explainability_empty_lineage():
    _, org_id, workspace_id, project_id, user_id = setup_tenant("emptylineage@company.com", "Empty Lineage Tenant")
    db = TestingSessionLocal()
    
    recommendation = AiRecommendation(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        recommendation_type="CARBON_HOTSPOT",
        title="Reduce emissions",
        estimated_emission_reduction=20.0,
        priority="CRITICAL",
        status="ACTIVE",
        recommendation_confidence_score=90.0
    )
    db.add(recommendation)
    db.commit()
    
    service = AiExplainabilityService(db)
    # Recommendation has no evidences/lineages -> should explain successfully and return empty lineage array
    exp = service.generate_explanation(org_id, workspace_id, project_id, None, "RECOMMENDATION", recommendation.id, user_id)
    
    assert exp.entity_type == "RECOMMENDATION"
    assert exp.entity_id == recommendation.id
    assert exp.explanation_payload["version"] == EXPLAINABILITY_METADATA_VERSION
    assert exp.explanation_payload["evidence"] == []
    db.close()
