import pytest
from fastapi.testclient import TestClient
from uuid import uuid4, UUID
from fastapi import HTTPException
import json
import hashlib
import httpx
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

from app.main import app
from app.core.database import Base
from app.models.models import (
    User, Organization, Workspace, Project, UserRole, ProcessAnalysis, Dataset,
    AiInsight, CarbonForecast, ScenarioSimulation, AiRecommendation, RecommendationEvidence,
    AiExplainability, ExplainabilityType, AuditLog, AiCopilotResponse, AIProvider, AIRequestType
)
from app.tests.test_ingestion import TestingSessionLocal, client, engine
from app.services.ai_copilot_service import (
    AiCopilotService, OLLAMA_MODEL_NAME, AI_PROMPT_VERSION, MAX_AI_RESPONSE_CHARS
)
from app.services.providers.provider_factory import ProviderFactory
from app.services.providers.ollama_provider import OllamaProvider

@pytest.fixture(autouse=True)
def run_around_tests():
    # Clean tables before each test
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

@patch("httpx.post")
def test_insight_summary_generation(mock_post):
    # Setup mock
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "This is a mocked insight summary narrative from Ollama."}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("insight@company.com", "Insight Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Baking furnace",
        severity="CRITICAL",
        confidence_score=95.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    # Pre-seed explainability record
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot", "severity": "CRITICAL"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    assert response.provider == "OLLAMA"
    assert response.request_type == "INSIGHT_SUMMARY"
    assert "mocked insight summary" in response.response_text.lower()
    db.close()

@patch("httpx.post")
def test_forecast_explanation_generation(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Mocked forecast explanation."}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("forecast@company.com", "Forecast Tenant")
    db = TestingSessionLocal()
    
    forecast = CarbonForecast(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        forecast_period="2027-Q1",
        forecast_method="LINEAR_TREND",
        predicted_emissions=500.0,
        lower_bound=400.0,
        upper_bound=600.0,
        forecast_confidence_score=90.0
    )
    db.add(forecast)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="FORECAST",
        entity_id=forecast.id,
        explanation_payload={"forecast_method": "LINEAR_TREND", "predicted_emissions": 500.0},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="FORECAST",
        entity_id=forecast.id,
        request_type="FORECAST_EXPLANATION",
        provider="OLLAMA",
        user_id=user_id
    )
    assert response.request_type == "FORECAST_EXPLANATION"
    assert "mocked forecast" in response.response_text.lower()
    db.close()

@patch("httpx.post")
def test_simulation_explanation_generation(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Mocked simulation narrative."}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("sim@company.com", "Sim Tenant")
    db = TestingSessionLocal()
    
    simulation = ScenarioSimulation(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        scenario_name="Decarbonization",
        scenario_type="EMISSION_REDUCTION",
        reduction_percentage=25.0,
        simulated_emissions=375.0,
        emission_reduction=125.0,
        simulation_confidence_score=75.0,
        baseline_emissions=500.0,
        input_parameters={}
    )
    db.add(simulation)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="SIMULATION",
        entity_id=simulation.id,
        explanation_payload={"scenario_type": "EMISSION_REDUCTION", "reduction_percentage": 25.0},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="SIMULATION",
        entity_id=simulation.id,
        request_type="SIMULATION_EXPLANATION",
        provider="OLLAMA",
        user_id=user_id
    )
    assert response.request_type == "SIMULATION_EXPLANATION"
    assert "mocked simulation" in response.response_text.lower()
    db.close()

@patch("httpx.post")
def test_recommendation_summary_generation(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Mocked recommendation narrative."}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("rec@company.com", "Rec Tenant")
    db = TestingSessionLocal()
    
    rec = AiRecommendation(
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
    db.add(rec)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="RECOMMENDATION",
        entity_id=rec.id,
        explanation_payload={"recommendation_type": "CARBON_HOTSPOT", "priority": "CRITICAL", "evidence": []},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="RECOMMENDATION",
        entity_id=rec.id,
        request_type="RECOMMENDATION_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    assert response.request_type == "RECOMMENDATION_SUMMARY"
    db.close()

@patch("httpx.post")
def test_executive_brief_generation(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Mocked executive brief."}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("exec@company.com", "Exec Tenant")
    db = TestingSessionLocal()
    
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
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="EXECUTIVE_BRIEF",
        provider="OLLAMA",
        user_id=user_id
    )
    assert response.request_type == "EXECUTIVE_BRIEF"
    db.close()

def test_provider_selection():
    prov = ProviderFactory.get_provider()
    assert isinstance(prov, OllamaProvider)
    assert prov.model_name == OLLAMA_MODEL_NAME

@patch("httpx.post")
def test_prompt_hash_creation(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Mocked response."}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("hash@company.com", "Hash Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Hash check",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    assert response.prompt_hash is not None
    assert len(response.prompt_hash) == 64  # SHA-256 length
    db.close()

@patch("httpx.post")
def test_prompt_hash_reproducibility(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Mocked response."}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("repro@company.com", "Repro Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Repro check",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    # Clear cache by bypassing or deleting
    response1 = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    hash1 = response1.prompt_hash
    # Wait, cache check is done on database, let's delete the first response to force second run
    db.query(AiCopilotResponse).delete()
    db.commit()
    
    response2 = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    assert hash1 == response2.prompt_hash
    db.close()

@patch("httpx.post")
def test_token_count_non_negative(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "A"}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("token@company.com", "Token Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Token count check",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    assert response.token_count >= 0
    db.close()

@patch("httpx.post")
def test_response_char_limit(mock_post):
    # Mock returning > 8000 characters
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "A" * 9000}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("charlimit@company.com", "Char Limit Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Char limit check",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    assert len(response.response_text) == MAX_AI_RESPONSE_CHARS
    db.close()

@patch("httpx.post")
def test_append_only_responses(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Mocked narrative"}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("append@company.com", "Append Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Append check",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    # First response
    response1 = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    # Bypass cache window by shifting creation timestamp back 6 minutes
    response1.created_at = datetime.utcnow() - timedelta(minutes=6)
    db.commit()
    
    # Second response
    response2 = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    assert response1.id != response2.id
    assert db.query(AiCopilotResponse).count() == 2
    db.close()

@patch("httpx.post")
def test_tenant_isolation(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Mocked narrative"}
    mock_post.return_value = mock_res

    _, org_a, ws_a, proj_a, user_a = setup_tenant("tenant_a@company.com", "Tenant A")
    _, org_b, ws_b, proj_b, user_b = setup_tenant("tenant_b@company.com", "Tenant B")
    
    db = TestingSessionLocal()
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
    
    exp_a = AiExplainability(
        tenant_id=org_a,
        workspace_id=ws_a,
        project_id=proj_a,
        entity_type="INSIGHT",
        entity_id=insight_a.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_a
    )
    db.add(exp_a)
    db.commit()
    
    service = AiCopilotService(db)
    # Requesting narrative for Tenant B using Tenant A's entity should fail with HTTP 404
    with pytest.raises(HTTPException) as exc:
        service.generate_response(
            tenant_id=org_b,
            workspace_id=ws_b,
            project_id=proj_b,
            analysis_id=None,
            entity_type="INSIGHT",
            entity_id=insight_a.id,
            request_type="INSIGHT_SUMMARY",
            provider="OLLAMA",
            user_id=user_b
        )
    assert exc.value.status_code == 404
    db.close()

@patch("httpx.post")
def test_workspace_isolation(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Mocked narrative"}
    mock_post.return_value = mock_res

    _, org_id, workspace_id_a, project_id_a, user_id = setup_tenant("ws_iso@company.com", "WS Isolation Tenant")
    db = TestingSessionLocal()
    
    # Create another workspace under the same organization
    workspace_b = Workspace(id=uuid4(), organization_id=org_id, name="Workspace B")
    db.add(workspace_b)
    db.commit()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id_a,
        project_id=project_id_a,
        insight_type="carbon_hotspot",
        title="Workspace insight",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id_a,
        project_id=project_id_a,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    # Workspace B and Project A context -> ownership validation triggers 404
    with pytest.raises(HTTPException) as exc:
        service.generate_response(
            tenant_id=org_id,
            workspace_id=workspace_b.id,
            project_id=project_id_a,
            analysis_id=None,
            entity_type="INSIGHT",
            entity_id=insight.id,
            request_type="INSIGHT_SUMMARY",
            provider="OLLAMA",
            user_id=user_id
        )
    assert exc.value.status_code == 404
    db.close()

def test_requires_analysis_ownership():
    headers, org_id, workspace_id, project_id, user_id = setup_tenant("aownership@company.com", "AOwnership Tenant")
    _, org_b, ws_b, proj_b, user_b = setup_tenant("bowner@company.com", "BOwner Tenant")
    
    db = TestingSessionLocal()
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
    
    analysis_b = ProcessAnalysis(
        id=uuid4(),
        tenant_id=org_b,
        workspace_id=ws_b,
        project_id=proj_b,
        dataset_id=dataset_b.id,
        status="COMPLETED"
    )
    db.add(analysis_b)
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Insight context",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()
    
    insight_id = insight.id
    analysis_b_id = analysis_b.id
    db.close()
    
    # Generate for Tenant A using Tenant B's analysis ID -> 404
    payload = {
        "workspace_id": str(workspace_id),
        "project_id": str(project_id),
        "analysis_id": str(analysis_b_id),
        "request_type": "INSIGHT_SUMMARY",
        "provider": "OLLAMA",
        "entity_type": "INSIGHT",
        "entity_id": str(insight_id)
    }
    res = client.post("/api/v1/copilot/generate", json=payload, headers=headers)
    assert res.status_code == 404

@patch("httpx.post")
def test_requires_explainability_record(mock_post):
    _, org_id, workspace_id, project_id, user_id = setup_tenant("noexp@company.com", "No Exp Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="No exp insight",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    db.commit()
    
    service = AiCopilotService(db)
    with patch.object(service.explainability_service, "generate_explanation", side_effect=Exception("Unavailable")):
        with pytest.raises(HTTPException) as exc:
            service.generate_response(
                tenant_id=org_id,
                workspace_id=workspace_id,
                project_id=project_id,
                analysis_id=None,
                entity_type="INSIGHT",
                entity_id=insight.id,
                request_type="INSIGHT_SUMMARY",
                provider="OLLAMA",
                user_id=user_id
            )
    assert exc.value.status_code == 400
    assert "Explainability record not found" in exc.value.detail
    
    # Verify no database inserts or audit logs
    assert db.query(AiCopilotResponse).count() == 0
    assert db.query(AuditLog).filter(AuditLog.action == "copilot_response_generated").count() == 0
    db.close()

@patch("httpx.post")
def test_router_delegates_to_service(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Mocked narrative"}
    mock_post.return_value = mock_res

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
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    insight_id = insight.id
    db.close()
    
    payload = {
        "workspace_id": str(workspace_id),
        "project_id": str(project_id),
        "request_type": "INSIGHT_SUMMARY",
        "provider": "OLLAMA",
        "entity_type": "INSIGHT",
        "entity_id": str(insight_id)
    }
    
    res = client.post("/api/v1/copilot/generate", json=payload, headers=headers)
    assert res.status_code == 200
    assert res.json()["success"] is True
    assert len(res.json()["data"]) == 1
    assert res.json()["data"][0]["provider"] == "OLLAMA"
    
    # Test GET list with filters
    get_res = client.get(f"/api/v1/copilot/responses?workspace_id={workspace_id}&project_id={project_id}&request_type=INSIGHT_SUMMARY&provider=OLLAMA", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["success"] is True
    assert len(get_res.json()["data"]) == 1

def test_provider_enum_validation():
    db = TestingSessionLocal()
    with pytest.raises(ValueError, match="Invalid provider"):
        AiCopilotResponse(
            tenant_id=uuid4(),
            workspace_id=uuid4(),
            project_id=uuid4(),
            entity_id=uuid4(),
            provider="INVALID_PROVIDER",
            model_name="qwen2.5:1.5b",
            request_type="INSIGHT_SUMMARY",
            prompt_version=1,
            prompt_hash="abc",
            response_text="narrative",
            token_count=10,
            execution_time_ms=100
        )
    db.close()

def test_request_type_validation():
    db = TestingSessionLocal()
    with pytest.raises(ValueError, match="Invalid request_type"):
        AiCopilotResponse(
            tenant_id=uuid4(),
            workspace_id=uuid4(),
            project_id=uuid4(),
            entity_id=uuid4(),
            provider="OLLAMA",
            model_name="qwen2.5:1.5b",
            request_type="INVALID_REQUEST_TYPE",
            prompt_version=1,
            prompt_hash="abc",
            response_text="narrative",
            token_count=10,
            execution_time_ms=100
        )
    db.close()

@patch("httpx.post")
def test_audit_payload_structure(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "narrative"}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("audit@company.com", "Audit Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Audit check",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    audit = db.query(AuditLog).filter(AuditLog.action == "copilot_response_generated").first()
    assert audit is not None
    
    details = json.loads(audit.details)
    assert details == {
        "request_type": "INSIGHT_SUMMARY",
        "provider": "OLLAMA",
        "entity_id": str(insight.id),
        "response_id": str(response.id),
        "model_name": OLLAMA_MODEL_NAME
    }
    
    # Assert no emissions, cost/financial details, or prompts are present in details string
    details_str = audit.details.lower()
    for forbidden in ["emission", "cost", "financial", "prompt", "explainability"]:
        assert forbidden not in details_str
    db.close()

@patch("httpx.post")
def test_ollama_timeout(mock_post):
    mock_post.side_effect = httpx.TimeoutException("Timeout")
    
    prov = ProviderFactory.get_provider()
    with pytest.raises(HTTPException) as exc:
        prov.generate("prompt")
    assert exc.value.status_code == 502 or exc.value.status_code == 504
    assert "unavailable" in exc.value.detail or "timeout" in exc.value.detail

@patch("httpx.post")
def test_ollama_unavailable(mock_post):
    mock_post.side_effect = Exception("Generic connection failure")
    
    prov = ProviderFactory.get_provider()
    with pytest.raises(HTTPException) as exc:
        prov.generate("prompt")
    assert exc.value.status_code == 502
    assert "unavailable" in exc.value.detail or "failure" in exc.value.detail

@patch("httpx.get")
def test_health_endpoint_healthy(mock_get):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {
        "models": [{"name": OLLAMA_MODEL_NAME}]
    }
    mock_get.return_value = mock_res
    
    res = client.get("/api/v1/copilot/health")
    assert res.status_code == 200
    assert res.json() == {
        "provider": "OLLAMA",
        "status": "healthy",
        "model": OLLAMA_MODEL_NAME
    }

@patch("httpx.get")
def test_health_endpoint_unhealthy(mock_get):
    mock_get.side_effect = Exception("Connection refused")
    
    res = client.get("/api/v1/copilot/health")
    assert res.status_code == 200
    assert res.json() == {
        "provider": "OLLAMA",
        "status": "unhealthy",
        "model": None
    }

@patch("httpx.post")
def test_metadata_contains_model_name(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {
        "response": (
            "1. Executive Summary\n- Structured text\n\n"
            "2. Root Causes\n- Cause 1\n\n"
            "3. Business Impact\n- High\n\n"
            "4. Recommended Actions\n- Action 1\n\n"
            "5. Expected Improvement\n- 10%\n\n"
            "6. Confidence Level\n- High"
        )
    }
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("meta_model@company.com", "Meta Model Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Meta model check",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    assert response.response_metadata["model"] == OLLAMA_MODEL_NAME
    db.close()

@patch("httpx.post")
def test_metadata_contains_prompt_version(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Mocked response."}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("meta_version@company.com", "Meta Version Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Meta version check",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    assert response.response_metadata["prompt_version"] == AI_PROMPT_VERSION
    db.close()

@patch("httpx.post")
def test_metadata_contains_execution_timestamp(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Mocked response."}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("meta_ts@company.com", "Meta TS Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Meta TS check",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    ts = response.response_metadata["execution_timestamp"]
    assert ts.endswith("Z")
    # Parse to check validity
    datetime.fromisoformat(ts[:-1])
    db.close()

@patch("httpx.post")
def test_response_cache_hit(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Original response"}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("cache_hit@company.com", "Cache Hit Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Cache hit check",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    
    # First execution -> triggers httpx call
    response1 = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    # Change mock value for second execution to verify we don't hit provider
    mock_res.json.return_value = {"response": "New response"}
    
    # Second execution -> cache hit (within 5 minutes)
    response2 = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    assert response1.id == response2.id
    assert response1.response_text == response2.response_text
    assert db.query(AiCopilotResponse).count() == 1
    db.close()

@patch("httpx.post")
def test_response_cache_miss(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Original response"}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("cache_miss@company.com", "Cache Miss Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Cache miss check",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    
    # First execution -> triggers httpx call
    response1 = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    # Manually shift response1's timestamp to > 5 minutes ago to force cache miss
    response1.created_at = datetime.utcnow() - timedelta(minutes=6)
    db.commit()
    
    # Change mock value for second execution to verify we hit provider
    mock_res.json.return_value = {"response": "New response"}
    
    # Second execution -> cache miss
    response2 = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    assert response1.id != response2.id
    assert response2.response_text == "New response"
    assert db.query(AiCopilotResponse).count() == 2
    db.close()

def test_model_name_constant_usage():
    # Verify the constant matches qwen3:8b
    assert OLLAMA_MODEL_NAME == "qwen3:8b"

@patch("httpx.post")
def test_prompt_not_persisted(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Mocked response."}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("prompt_persist@company.com", "Prompt Persist Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Prompt persist check",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    # Assert that prompt text is not stored in any column or __dict__ of the persisted model
    for key, val in response.__dict__.items():
        if isinstance(val, str):
            assert "sustainability analyst" not in val.lower()
            assert "key finding" not in val.lower()
    db.close()

@patch("httpx.post")
def test_prompt_not_in_audit_payload(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "narrative"}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("prompt_audit@company.com", "Prompt Audit Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Prompt audit check",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    audit = db.query(AuditLog).filter(AuditLog.action == "copilot_response_generated").first()
    assert audit is not None
    assert "sustainability analyst" not in audit.details.lower()
    assert "key finding" not in audit.details.lower()
    db.close()

@patch("httpx.post")
def test_prompt_not_in_metadata(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "narrative"}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("prompt_meta@company.com", "Prompt Meta Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Prompt meta check",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    meta_str = json.dumps(response.response_metadata).lower()
    assert "sustainability analyst" not in meta_str
    assert "key finding" not in meta_str
    db.close()

@patch("httpx.post")
def test_prompt_hash_persisted(mock_post):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "narrative"}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("hash_persist@company.com", "Hash Persist Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Hash persist check",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    assert response.prompt_hash is not None
    assert len(response.prompt_hash) == 64
    db.close()

@patch("app.services.ai_copilot_service.time.monotonic")
@patch("httpx.post")
def test_end_to_end_ollama_generation(mock_post, mock_monotonic):
    current_time = [1.0]
    def mock_mono():
        current_time[0] += 0.05
        return current_time[0]
    mock_monotonic.side_effect = mock_mono

    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Mocked end-to-end response text"}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("e2e_ollama@company.com", "E2E Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="E2E Furnace",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    assert response.response_text == "Mocked end-to-end response text"
    assert response.prompt_hash is not None
    assert len(response.prompt_hash) == 64
    assert response.token_count > 0
    assert response.execution_time_ms > 0
    
    persisted = db.query(AiCopilotResponse).filter(AiCopilotResponse.id == response.id).first()
    assert persisted is not None
    
    audit = db.query(AuditLog).filter(
        AuditLog.action == "copilot_response_generated",
        AuditLog.tenant_id == org_id
    ).first()
    assert audit is not None
    assert str(response.id) in audit.details
    db.close()

@patch("app.services.ai_copilot_service.time.monotonic")
@patch("httpx.post")
def test_copilot_response_persistence_metadata(mock_post, mock_monotonic):
    current_time = [1.0]
    def mock_mono():
        current_time[0] += 0.05
        return current_time[0]
    mock_monotonic.side_effect = mock_mono

    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Persistence metadata validation response"}
    mock_post.return_value = mock_res

    _, org_id, workspace_id, project_id, user_id = setup_tenant("persist_meta@company.com", "Persist Meta Tenant")
    db = TestingSessionLocal()
    
    insight = AiInsight(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        insight_type="carbon_hotspot",
        title="Metadata test",
        severity="CRITICAL",
        confidence_score=90.0,
        status="ACTIVE"
    )
    db.add(insight)
    
    exp = AiExplainability(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        entity_type="INSIGHT",
        entity_id=insight.id,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp)
    db.commit()
    
    service = AiCopilotService(db)
    response = service.generate_response(
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=insight.id,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )
    
    assert response.provider == "OLLAMA"
    assert response.model_name == OLLAMA_MODEL_NAME
    assert response.token_count > 0
    assert response.execution_time_ms > 0
    assert len(response.prompt_hash) == 64
    assert response.created_at is not None
    db.close()

@patch("app.services.ai_copilot_service.time.monotonic")
@patch("httpx.post")
def test_cache_isolation_workspace_project(mock_post, mock_monotonic):
    current_time = [1.0]
    def mock_mono():
        current_time[0] += 0.05
        return current_time[0]
    mock_monotonic.side_effect = mock_mono

    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.json.return_value = {"response": "Response Text"}
    mock_post.return_value = mock_res

    _, org_id, ws_a, proj_a, user_id = setup_tenant("cache_iso@company.com", "Cache Iso Tenant")
    db = TestingSessionLocal()
    
    ws_b = Workspace(id=uuid4(), organization_id=org_id, name="Workspace B")
    db.add(ws_b)
    db.commit()
    
    proj_b = Project(id=uuid4(), workspace_id=ws_b.id, name="Project B")
    db.add(proj_b)
    db.commit()

    entity_id_shared = uuid4()

    exp_a = AiExplainability(
        tenant_id=org_id,
        workspace_id=ws_a,
        project_id=proj_a,
        entity_type="INSIGHT",
        entity_id=entity_id_shared,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp_a)

    exp_b = AiExplainability(
        tenant_id=org_id,
        workspace_id=ws_b.id,
        project_id=proj_b.id,
        entity_type="INSIGHT",
        entity_id=entity_id_shared,
        explanation_payload={"insight_type": "carbon_hotspot"},
        created_by=user_id
    )
    db.add(exp_b)
    db.commit()

    service = AiCopilotService(db)

    response1 = service.generate_response(
        tenant_id=org_id,
        workspace_id=ws_a,
        project_id=proj_a,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=entity_id_shared,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )

    mock_res.json.return_value = {"response": "Different response"}
    response2 = service.generate_response(
        tenant_id=org_id,
        workspace_id=ws_b.id,
        project_id=proj_b.id,
        analysis_id=None,
        entity_type="INSIGHT",
        entity_id=entity_id_shared,
        request_type="INSIGHT_SUMMARY",
        provider="OLLAMA",
        user_id=user_id
    )

    assert response1.id != response2.id
    assert response2.response_text == "Different response"
    db.close()

