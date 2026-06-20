import pytest
import json
from uuid import uuid4, UUID
from datetime import datetime
from unittest.mock import patch, MagicMock

from app.main import app
from app.core.database import Base
from app.models.models import (
    User, Organization, Workspace, Project, UserRole, ProcessAnalysis,
    ConformanceResult, CarbonForecast, ScenarioSimulation, CarbonAttribution, AuditLog, ScenarioType, Dataset
)
from app.tests.test_ingestion import TestingSessionLocal, client, engine

@pytest.fixture(autouse=True)
def run_around_tests():
    # Clean tables before each test using the shared test engine
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield

def setup_tenant_and_project(db, email="tenant@company.com", org_name="Tenant Corp"):
    signup_res = client.post("/api/auth/signup", json={"email": email, "password": "password"})
    assert signup_res.status_code in (201, 400)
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

def test_simulation_generation_and_calculation():
    db = TestingSessionLocal()
    org_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    # Seed CarbonForecast
    forecast = CarbonForecast(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=analysis_id,
        forecast_period="2027-Q1",
        forecast_method="LINEAR_TREND",
        predicted_emissions=1000.0,
        lower_bound=900.0,
        upper_bound=1100.0,
        forecast_confidence_score=85.0
    )
    db.add(forecast)
    db.commit()

    # Run simulation via POST /api/v1/copilot/simulations/run
    res = client.post(
        "/api/v1/copilot/simulations/run",
        headers=headers,
        json={
            "workspace_id": str(workspace_id),
            "project_id": str(project_id),
            "analysis_id": str(analysis_id),
            "scenario_name": "Test Simulation",
            "scenario_description": "Reduce emissions by 20%",
            "scenario_type": "EMISSION_REDUCTION",
            "baseline_reduction_percent": 20.0
        }
    )
    assert res.status_code == 201
    res_json = res.json()
    assert res_json["success"] is True
    data = res_json["data"]
    assert data["baseline_emissions"] == 1000.0
    assert data["simulated_emissions"] == 800.0
    assert data["emission_reduction"] == 200.0
    assert data["reduction_percentage"] == 20.0
    assert data["scenario_type"] == "EMISSION_REDUCTION"
    assert data["simulation_confidence_score"] == 85.0
    assert data["simulation_metadata"]["baseline_source"] == "forecast"
    assert data["simulation_metadata"]["forecast_period"] == "2027-Q1"

    # Verify DB record exists - cast ID to UUID
    db_sim = db.query(ScenarioSimulation).filter_by(id=UUID(data["id"])).first()
    assert db_sim is not None
    assert db_sim.simulated_emissions == 800.0
    assert db_sim.scenario_type == "EMISSION_REDUCTION"

    # Verify Audit log was created
    audit = db.query(AuditLog).filter_by(tenant_id=org_id, action="simulation_executed").first()
    assert audit is not None
    
    # Audit payload must be JSON and contain simulation_id, scenario_type, baseline_source, and reduction_percentage.
    # It must NOT contain any emissions values.
    audit_payload = json.loads(audit.details)
    assert "simulation_id" in audit_payload
    assert audit_payload["scenario_type"] == "EMISSION_REDUCTION"
    assert audit_payload["baseline_source"] == "forecast"
    assert audit_payload["reduction_percentage"] == 20.0
    assert "baseline_emissions" not in audit_payload
    assert "simulated_emissions" not in audit_payload
    assert "emission_reduction" not in audit_payload

    db.close()

def test_simulation_confidence_score_bounds():
    db = TestingSessionLocal()
    org_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    # Seed CarbonForecast with out-of-bounds confidence score (120.0)
    forecast = CarbonForecast(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=analysis_id,
        forecast_period="2027-Q1",
        forecast_method="LINEAR_TREND",
        predicted_emissions=1000.0,
        lower_bound=900.0,
        upper_bound=1100.0,
        forecast_confidence_score=120.0
    )
    db.add(forecast)
    db.commit()

    res = client.post(
        "/api/v1/copilot/simulations/run",
        headers=headers,
        json={
            "workspace_id": str(workspace_id),
            "project_id": str(project_id),
            "analysis_id": str(analysis_id),
            "scenario_name": "Test Simulation Bounds",
            "scenario_type": "EMISSION_REDUCTION",
            "baseline_reduction_percent": 10.0
        }
    )
    assert res.status_code == 201
    data = res.json()["data"]
    # Must be clamped to 100.0
    assert data["simulation_confidence_score"] == 100.0

    # Now test historical baseline fallback (defaults to 70.0)
    db.delete(forecast)
    db.commit()

    # Add conformance result
    conf = ConformanceResult(
        id=uuid4(),
        analysis_id=analysis_id,
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        fitness_score=0.9,
        precision_score=0.9,
        carbon_fitness_score=0.9,
        carbon_budget=1000.0,
        actual_emissions=500.0,
        excess_emissions=0.0,
        budget_exceeded=False
    )
    db.add(conf)
    db.commit()

    res = client.post(
        "/api/v1/copilot/simulations/run",
        headers=headers,
        json={
            "workspace_id": str(workspace_id),
            "project_id": str(project_id),
            "analysis_id": str(analysis_id),
            "scenario_name": "Test Simulation Conformance Baseline",
            "scenario_type": "EMISSION_REDUCTION",
            "baseline_reduction_percent": 10.0
        }
    )
    assert res.status_code == 201
    data = res.json()["data"]
    # Historical baseline must default to 70.0
    assert data["simulation_confidence_score"] == 70.0
    assert data["simulation_metadata"]["baseline_source"] == "conformance"

    db.close()

def test_simulation_versioning_and_append_only():
    db = TestingSessionLocal()
    org_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    # Seed CarbonAttribution emissions
    attr = CarbonAttribution(
        id=uuid4(),
        analysis_id=analysis_id,
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        activity_name="Activity 1",
        emission_factor_id=uuid4(),
        emissions=350.0
    )
    db.add(attr)
    db.commit()

    # Run first simulation
    res1 = client.post(
        "/api/v1/copilot/simulations/run",
        headers=headers,
        json={
            "workspace_id": str(workspace_id),
            "project_id": str(project_id),
            "analysis_id": str(analysis_id),
            "scenario_name": "Simulation v1",
            "scenario_type": "PROCESS_EFFICIENCY",
            "baseline_reduction_percent": 15.0
        }
    )
    assert res1.status_code == 201
    id1 = res1.json()["data"]["id"]

    # Run second simulation (same payload)
    res2 = client.post(
        "/api/v1/copilot/simulations/run",
        headers=headers,
        json={
            "workspace_id": str(workspace_id),
            "project_id": str(project_id),
            "analysis_id": str(analysis_id),
            "scenario_name": "Simulation v2",
            "scenario_type": "PROCESS_EFFICIENCY",
            "baseline_reduction_percent": 15.0
        }
    )
    assert res2.status_code == 201
    id2 = res2.json()["data"]["id"]

    assert id1 != id2

    # Verify both exist in database
    sims = db.query(ScenarioSimulation).filter_by(project_id=project_id).all()
    assert len(sims) == 2

    db.close()

def test_simulation_tenant_and_workspace_isolation():
    db = TestingSessionLocal()
    org_a_id, workspace_a_id, project_a_id, analysis_a_id, user_a_id, headers_a = setup_tenant_and_project(db, "tenant_a@test.com", "Tenant A")
    org_b_id, workspace_b_id, project_b_id, analysis_b_id, user_b_id, headers_b = setup_tenant_and_project(db, "tenant_b@test.com", "Tenant B")

    # Seed forecast in Tenant B
    forecast_b = CarbonForecast(
        id=uuid4(),
        tenant_id=org_b_id,
        workspace_id=workspace_b_id,
        project_id=project_b_id,
        analysis_id=analysis_b_id,
        forecast_period="2027-Q1",
        forecast_method="LINEAR_TREND",
        predicted_emissions=1000.0,
        lower_bound=900.0,
        upper_bound=1100.0,
        forecast_confidence_score=80.0
    )
    db.add(forecast_b)
    db.commit()

    # Tenant A tries to run simulation using Tenant B's project_id
    res = client.post(
        "/api/v1/copilot/simulations/run",
        headers=headers_a,
        json={
            "workspace_id": str(workspace_b_id),
            "project_id": str(project_b_id),
            "analysis_id": str(analysis_b_id),
            "scenario_name": "Cross Tenant simulation",
            "scenario_type": "EMISSION_REDUCTION",
            "baseline_reduction_percent": 10.0
        }
    )
    assert res.status_code == 404

    # Seed simulation in Tenant B
    sim_b = ScenarioSimulation(
        tenant_id=org_b_id,
        workspace_id=workspace_b_id,
        project_id=project_b_id,
        analysis_id=analysis_b_id,
        scenario_name="B simulation",
        input_parameters={"baseline_reduction_percent": 10},
        baseline_emissions=1000.0,
        simulated_emissions=900.0,
        emission_reduction=100.0,
        reduction_percentage=10.0,
        scenario_type="EMISSION_REDUCTION",
        simulation_confidence_score=80.0
    )
    db.add(sim_b)
    db.commit()

    # Tenant A tries to list Tenant B's simulations (filters workspace_b_id)
    res_list = client.get(
        f"/api/v1/copilot/simulations?workspace_id={workspace_b_id}",
        headers=headers_a
    )
    assert res_list.status_code == 404

    # Tenant A tries to list simulations generally
    res_list_all = client.get(
        "/api/v1/copilot/simulations",
        headers=headers_a
    )
    assert res_list_all.status_code == 200
    data = res_list_all.json()["data"]
    for item in data:
        assert item["id"] != str(sim_b.id)

    db.close()

def test_simulation_sorting_whitelist():
    db = TestingSessionLocal()
    org_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    # Seed a forecast
    forecast = CarbonForecast(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=analysis_id,
        forecast_period="2027-Q1",
        forecast_method="LINEAR_TREND",
        predicted_emissions=1000.0,
        lower_bound=900.0,
        upper_bound=1100.0,
        forecast_confidence_score=80.0
    )
    db.add(forecast)
    db.commit()

    # Create 2 simulations
    client.post(
        "/api/v1/copilot/simulations/run",
        headers=headers,
        json={
            "workspace_id": str(workspace_id),
            "project_id": str(project_id),
            "analysis_id": str(analysis_id),
            "scenario_name": "A Sim",
            "scenario_type": "EMISSION_REDUCTION",
            "baseline_reduction_percent": 10.0
        }
    )
    client.post(
        "/api/v1/copilot/simulations/run",
        headers=headers,
        json={
            "workspace_id": str(workspace_id),
            "project_id": str(project_id),
            "analysis_id": str(analysis_id),
            "scenario_name": "B Sim",
            "scenario_type": "EMISSION_REDUCTION",
            "baseline_reduction_percent": 20.0
        }
    )

    # Test invalid sort_by falls back to created_at safely
    res = client.get(
        f"/api/v1/copilot/simulations?workspace_id={workspace_id}&sort_by=invalid_column&sort_order=asc",
        headers=headers
    )
    assert res.status_code == 200

    # Test valid sort_by scenario_name asc
    res2 = client.get(
        f"/api/v1/copilot/simulations?workspace_id={workspace_id}&sort_by=scenario_name&sort_order=asc",
        headers=headers
    )
    assert res2.status_code == 200
    names = [s["scenario_name"] for s in res2.json()["data"]]
    assert names == ["A Sim", "B Sim"]

    db.close()

def test_invalid_reduction_percentage():
    db = TestingSessionLocal()
    org_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    res = client.post(
        "/api/v1/copilot/simulations/run",
        headers=headers,
        json={
            "workspace_id": str(workspace_id),
            "project_id": str(project_id),
            "analysis_id": str(analysis_id),
            "scenario_name": "Invalid reduction percent",
            "scenario_type": "EMISSION_REDUCTION",
            "baseline_reduction_percent": 120.0
        }
    )
    assert res.status_code == 422

    res2 = client.post(
        "/api/v1/copilot/simulations/run",
        headers=headers,
        json={
            "workspace_id": str(workspace_id),
            "project_id": str(project_id),
            "analysis_id": str(analysis_id),
            "scenario_name": "Invalid reduction percent negative",
            "scenario_type": "EMISSION_REDUCTION",
            "baseline_reduction_percent": -5.0
        }
    )
    assert res2.status_code == 422

    db.close()

def test_simulation_requires_analysis_ownership():
    db = TestingSessionLocal()
    org_a_id, workspace_a_id, project_a_id, analysis_a_id, user_a_id, headers_a = setup_tenant_and_project(db, "tenant_a_owner@test.com", "Tenant A")
    org_b_id, workspace_b_id, project_b_id, analysis_b_id, user_b_id, headers_b = setup_tenant_and_project(db, "tenant_b_owner@test.com", "Tenant B")

    # Tenant A tries to run simulation referencing Tenant B's analysis_id (while using workspace_a_id and project_a_id)
    res = client.post(
        "/api/v1/copilot/simulations/run",
        headers=headers_a,
        json={
            "workspace_id": str(workspace_a_id),
            "project_id": str(project_a_id),
            "analysis_id": str(analysis_b_id),
            "scenario_name": "Cross Tenant analysis simulation",
            "scenario_type": "EMISSION_REDUCTION",
            "baseline_reduction_percent": 10.0
        }
    )
    assert res.status_code == 404
    sims_count = db.query(ScenarioSimulation).count()
    assert sims_count == 0
    audits = db.query(AuditLog).filter_by(action="simulation_executed").count()
    assert audits == 0

    db.close()

def test_simulation_requires_baseline_data():
    db = TestingSessionLocal()
    org_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    # Try running simulation when there is no CarbonForecast, ConformanceResult, or CarbonAttribution
    res = client.post(
        "/api/v1/copilot/simulations/run",
        headers=headers,
        json={
            "workspace_id": str(workspace_id),
            "project_id": str(project_id),
            "analysis_id": str(analysis_id),
            "scenario_name": "No baseline data simulation",
            "scenario_type": "EMISSION_REDUCTION",
            "baseline_reduction_percent": 10.0
        }
    )
    assert res.status_code == 400
    assert "No baseline emissions available" in res.json()["errors"][0]["message"]

    sims_count = db.query(ScenarioSimulation).count()
    assert sims_count == 0
    audits = db.query(AuditLog).filter_by(action="simulation_executed").count()
    assert audits == 0

    db.close()

def test_router_delegates_to_service():
    db = TestingSessionLocal()
    org_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    with patch("app.services.scenario_simulation_service.ScenarioSimulationService.run_simulation") as mock_run:
        mock_run.return_value = ScenarioSimulation(
            id=uuid4(),
            tenant_id=org_id,
            workspace_id=workspace_id,
            project_id=project_id,
            analysis_id=analysis_id,
            scenario_name="Mocked Simulation",
            input_parameters={"baseline_reduction_percent": 10.0},
            baseline_emissions=100.0,
            simulated_emissions=90.0,
            emission_reduction=10.0,
            reduction_percentage=10.0,
            scenario_type="EMISSION_REDUCTION",
            simulation_confidence_score=70.0,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            is_deleted=False
        )

        res = client.post(
            "/api/v1/copilot/simulations/run",
            headers=headers,
            json={
                "workspace_id": str(workspace_id),
                "project_id": str(project_id),
                "analysis_id": str(analysis_id),
                "scenario_name": "Mocked Simulation",
                "scenario_type": "EMISSION_REDUCTION",
                "baseline_reduction_percent": 10.0
            }
        )
        assert res.status_code == 201
        mock_run.assert_called_once()

    db.close()

def test_invalid_scenario_type():
    db = TestingSessionLocal()
    org_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    res = client.post(
        "/api/v1/copilot/simulations/run",
        headers=headers,
        json={
            "workspace_id": str(workspace_id),
            "project_id": str(project_id),
            "analysis_id": str(analysis_id),
            "scenario_name": "Invalid scenario type",
            "scenario_type": "INVALID_TYPE_ENUM_VALUE",
            "baseline_reduction_percent": 10.0
        }
    )
    assert res.status_code == 422
    db.close()

def test_forecast_dependency_ownership():
    db = TestingSessionLocal()
    org_a_id, workspace_a_id, project_a_id, analysis_a_id, user_a_id, headers_a = setup_tenant_and_project(db, "tenant_a_dep@test.com", "Tenant A")
    org_b_id, workspace_b_id, project_b_id, analysis_b_id, user_b_id, headers_b = setup_tenant_and_project(db, "tenant_b_dep@test.com", "Tenant B")

    # Seed a forecast where project_id matches Tenant A's project_a_id,
    # but tenant_id or workspace_id belongs to Tenant B!
    mismatched_forecast = CarbonForecast(
        id=uuid4(),
        tenant_id=org_b_id,
        workspace_id=workspace_b_id,
        project_id=project_a_id,
        analysis_id=None,
        forecast_period="2027-Q1",
        forecast_method="LINEAR_TREND",
        predicted_emissions=1000.0,
        lower_bound=950.0,
        upper_bound=1050.0,
        forecast_confidence_score=90.0
    )
    db.add(mismatched_forecast)
    db.commit()

    # Tenant A tries to run simulation for project_a_id
    res = client.post(
        "/api/v1/copilot/simulations/run",
        headers=headers_a,
        json={
            "workspace_id": str(workspace_a_id),
            "project_id": str(project_a_id),
            "analysis_id": str(analysis_a_id),
            "scenario_name": "Test Mismatched Forecast",
            "scenario_type": "EMISSION_REDUCTION",
            "baseline_reduction_percent": 10.0
        }
    )
    # Must return HTTP 404 due to forecast ownership mismatch
    assert res.status_code == 404

    db.close()

def test_simulation_metadata_version_present():
    db = TestingSessionLocal()
    org_id, workspace_id, project_id, analysis_id, user_id, headers = setup_tenant_and_project(db)

    # Seed CarbonForecast
    forecast = CarbonForecast(
        id=uuid4(),
        tenant_id=org_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=analysis_id,
        forecast_period="2027-Q1",
        forecast_method="LINEAR_TREND",
        predicted_emissions=1000.0,
        lower_bound=900.0,
        upper_bound=1100.0,
        forecast_confidence_score=85.0
    )
    db.add(forecast)
    db.commit()

    res = client.post(
        "/api/v1/copilot/simulations/run",
        headers=headers,
        json={
            "workspace_id": str(workspace_id),
            "project_id": str(project_id),
            "analysis_id": str(analysis_id),
            "scenario_name": "Test Metadata Version",
            "scenario_type": "EMISSION_REDUCTION",
            "baseline_reduction_percent": 10.0
        }
    )
    assert res.status_code == 201
    data = res.json()["data"]
    assert data["simulation_metadata"]["simulation_version"] == 1
    assert data["simulation_metadata"]["baseline_source"] == "forecast"
    assert data["simulation_metadata"]["reduction_percent"] == 10.0

    db.close()
