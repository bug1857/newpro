import pytest
from fastapi.testclient import TestClient
from uuid import uuid4, UUID
from datetime import datetime

from app.main import app
from app.core.database import Base
from app.models.models import (
    User, Organization, Workspace, Project, UserRole,
    AiInsight, CarbonForecast, ScenarioSimulation, AiRecommendation, RecommendationEvidence
)
from app.tests.test_ingestion import TestingSessionLocal, client, engine

@pytest.fixture(autouse=True)
def run_around_tests():
    # Clean tables before each test using the shared test_ingest engine
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield

def test_sprint6_imports():
    # Verify repositories can be imported
    from app.repositories.ai_insight_repository import AiInsightRepository
    from app.repositories.carbon_forecast_repository import CarbonForecastRepository
    from app.repositories.scenario_simulation_repository import ScenarioSimulationRepository
    from app.repositories.ai_recommendation_repository import AiRecommendationRepository
    from app.repositories.recommendation_evidence_repository import RecommendationEvidenceRepository

    # Verify services can be imported
    from app.services.ai_insight_service import AiInsightService
    from app.services.carbon_forecast_service import CarbonForecastService
    from app.services.scenario_simulation_service import ScenarioSimulationService
    from app.services.ai_recommendation_service import AiRecommendationService
    from app.services.explainability_service import ExplainabilityService

    # Verify router can be imported
    from app.routers import copilot
    assert copilot.router is not None

def test_copilot_endpoints_placeholder():
    # Setup Tenant A: signup, login, retrieve headers
    signup_res = client.post("/api/auth/signup", json={"email": "copilot_user@company.com", "password": "password"})
    assert signup_res.status_code == 201
    login_res = client.post("/api/auth/login", json={"email": "copilot_user@company.com", "password": "password"})
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create Organization, Workspace, Project, and UserRole
    db = TestingSessionLocal()
    user = db.query(User).filter(User.email == "copilot_user@company.com").first()

    org = Organization(id=uuid4(), name="Copilot Tenant")
    db.add(org)
    role = UserRole(user_id=user.id, organization_id=org.id, role="Admin")
    db.add(role)
    db.commit()

    workspace = Workspace(id=uuid4(), organization_id=org.id, name="Copilot Workspace")
    db.add(workspace)
    db.commit()

    project = Project(id=uuid4(), workspace_id=workspace.id, name="Copilot Project")
    db.add(project)
    db.commit()

    org_id = org.id
    workspace_id = workspace.id
    project_id = project.id
    db.close()

    # 1. Test GET /insights
    insights_res = client.get(f"/api/v1/copilot/insights?tenant_id={org_id}", headers=headers)
    assert insights_res.status_code == 200
    assert insights_res.json()["success"] is True
    assert insights_res.json()["data"] == []

    # 2. Test GET /forecasts
    forecasts_res = client.get(f"/api/v1/copilot/forecasts?tenant_id={org_id}", headers=headers)
    assert forecasts_res.status_code == 200
    assert forecasts_res.json()["success"] is True
    assert forecasts_res.json()["data"] == []

    # 4. Test GET /simulations (empty initially)
    sims_res = client.get(f"/api/v1/copilot/simulations?workspace_id={workspace_id}", headers=headers)
    assert sims_res.status_code == 200
    assert sims_res.json()["success"] is True
    assert sims_res.json()["data"] == []

    # Seed CarbonForecast for the project so that /run can succeed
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
    db.close()

    # 3. Test POST /simulations/run
    simulation_payload = {
        "workspace_id": str(workspace_id),
        "project_id": str(project_id),
        "scenario_name": "Grid Decarbonization",
        "scenario_type": "EMISSION_REDUCTION",
        "baseline_reduction_percent": 40.0
    }
    sim_post_res = client.post("/api/v1/copilot/simulations/run", json=simulation_payload, headers=headers)
    assert sim_post_res.status_code == 201
    assert sim_post_res.json()["success"] is True

    # 5. Test GET /recommendations
    recs_res = client.get(f"/api/v1/copilot/recommendations?tenant_id={org_id}", headers=headers)
    assert recs_res.status_code == 200
    assert recs_res.json()["success"] is True
    assert recs_res.json()["data"] == []

    # 6. Test GET /recommendations/{id}/evidence
    random_id = uuid4()
    evidence_res = client.get(f"/api/v1/copilot/recommendations/{random_id}/evidence?tenant_id={org_id}", headers=headers)
    assert evidence_res.status_code == 200
    assert evidence_res.json()["success"] is True
    assert evidence_res.json()["data"] == []
