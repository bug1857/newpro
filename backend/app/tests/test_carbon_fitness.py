import pytest
import json
import uuid
from uuid import uuid4, UUID
from datetime import datetime
from unittest.mock import patch

from app.main import app
from app.core.database import Base
from app.models.models import (
    User, Organization, Workspace, Project, UserRole, ProcessAnalysis,
    ConformanceResult, ScenarioSimulation, ScenarioType, ReferenceModel
)
from app.tests.test_ingestion import TestingSessionLocal, client, engine
from app.services.carbon_fitness_service import CarbonFitnessService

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

    analysis = ProcessAnalysis(
        id=uuid4(),
        tenant_id=org.id,
        workspace_id=workspace.id,
        project_id=project.id,
        dataset_id=uuid4(),
        status="completed"
    )
    db.add(analysis)
    db.commit()

    ref_model = ReferenceModel(
        id=uuid4(),
        tenant_id=org.id,
        workspace_id=workspace.id,
        project_id=project.id,
        model_name="Reference PNML",
        version=1,
        model_definition={"format": "pnml", "content": "<pnml></pnml>", "carbon_budget": 10000.0}
    )
    db.add(ref_model)
    db.commit()

    return org, workspace, project, analysis, ref_model, headers

# ------------------------------------------------------------------
# Unit Tests
# ------------------------------------------------------------------

def test_carbon_fitness_formula_and_bounds():
    db = TestingSessionLocal()
    service = CarbonFitnessService(db)
    
    # Sustainability Fitness = 0.6 * process + 0.4 * carbon
    s_fit = service.calculate_sustainability_fitness(process_fitness=0.90, carbon_fitness=0.80)
    assert s_fit["sustainability_fitness"] == round(0.6 * 0.90 + 0.4 * 0.80, 2)
    assert s_fit["process_fitness"] == 0.90
    assert s_fit["carbon_fitness"] == 0.80

    db.close()

@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_summary")
def test_calculate_object_carbon_fitness(mock_summary):
    db = TestingSessionLocal()
    org, workspace, project, analysis, ref_model, _ = setup_tenant_and_project(db)
    service = CarbonFitnessService(db)

    # 1. Under budget: actual = 8000, budget = 10000 -> fitness = 1 - 0.8 = 0.20
    mock_summary.return_value = {"total_object_emissions": 8000.0}
    fit = service.calculate_object_carbon_fitness(analysis.id)
    assert fit["carbon_fitness"] == 0.20
    assert fit["carbon_budget_kg"] == 10000.0
    assert fit["actual_emissions_kg"] == 8000.0
    assert fit["budget_utilization_pct"] == 80.0

    # 2. Over budget: actual = 12000, budget = 10000 -> fitness = 1 - 1.2 = -0.2 -> normalized to 0.0
    mock_summary.return_value = {"total_object_emissions": 12000.0}
    fit = service.calculate_object_carbon_fitness(analysis.id)
    assert fit["carbon_fitness"] == 0.0
    assert fit["actual_emissions_kg"] == 12000.0
    assert fit["budget_utilization_pct"] == 120.0

    db.close()

@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_objects")
@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_summary")
def test_violation_detection_and_severity_thresholds(mock_summary, mock_objects):
    db = TestingSessionLocal()
    org, workspace, project, analysis, ref_model, _ = setup_tenant_and_project(db)
    service = CarbonFitnessService(db)

    # 1. actual = 12500, budget = 10000 -> 25% overrun -> severity = HIGH (threshold: <= 25% is MEDIUM, 25-50% is HIGH)
    mock_summary.return_value = {"total_object_emissions": 12600.0}
    # Mocking sample carbon objects to trigger supplier, route, and air freight violations
    mock_objects.return_value = [
        {"object_id": "SUP-001", "object_type": "Supplier", "emissions": 60000.0}, # Over 50000 limit -> (60k-50k)/50k = 20% -> MEDIUM
        {"object_id": "SHIP-001", "object_type": "Shipment", "emissions": 160000.0}, # Over 100k limit -> 60% -> CRITICAL
        {"object_id": "TRANS-001", "object_type": "Transport", "emissions": 23000.0} # Over 20k limit -> 15% -> MEDIUM
    ]

    violations = service.detect_green_violations(analysis.id)
    types = [v["violation_type"] for v in violations]
    assert "CARBON_BUDGET_EXCEEDED" in types
    assert "HIGH_EMISSION_SUPPLIER" in types
    assert "HIGH_EMISSION_ROUTE" in types
    assert "UNNECESSARY_AIR_FREIGHT" in types
    assert "EXCESSIVE_TRANSPORT_DISTANCE" in types

    budget_violation = next(v for v in violations if v["violation_type"] == "CARBON_BUDGET_EXCEEDED")
    assert budget_violation["severity"] == "HIGH"  # (12600 - 10000)/10000 = 26% -> HIGH

    supplier_violation = next(v for v in violations if v["violation_type"] == "HIGH_EMISSION_SUPPLIER")
    assert supplier_violation["severity"] == "MEDIUM"

    air_violation = next(v for v in violations if v["violation_type"] == "UNNECESSARY_AIR_FREIGHT")
    assert air_violation["severity"] == "CRITICAL"

    db.close()

def test_recommendation_ranking_contract():
    db = TestingSessionLocal()
    service = CarbonFitnessService(db)
    recs = service.generate_green_recommendations(uuid4())
    
    # Expected order: Transport Alternatives (saves 91k), Supplier Swaps (saves 35k), Route Optimizations (saves 7.5k)
    assert recs[0]["recommendation_type"] == "transport_alternatives"
    assert recs[1]["recommendation_type"] == "supplier_swaps"
    assert recs[2]["recommendation_type"] == "route_optimizations"
    
    for r in recs:
        assert "confidence" in r
        assert "expected_carbon_reduction_kg" in r
        assert "fitness_preservation" in r

    db.close()

# ------------------------------------------------------------------
# Integration Tests
# ------------------------------------------------------------------

@patch("app.services.object_simulation_service.ObjectSimulationService.get_latest")
@patch("app.services.object_interaction_service.ObjectInteractionService.get_latest")
@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_objects")
@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_summary")
@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_latest")
@patch("app.services.object_conformance_service.ObjectConformanceService.get_summary")
@patch("app.services.object_conformance_service.ObjectConformanceService.get_latest")
@patch("app.services.ocel_service.OcelGenerationService.get_latest")
def test_carbon_fitness_api_lifecycle(mock_ocel, mock_conformance, mock_conf_sum, mock_carb_latest, mock_carb_sum, mock_carb_objs, mock_interaction, mock_simulation):
    db = TestingSessionLocal()
    org, workspace, project, analysis, ref_model, headers = setup_tenant_and_project(db)

    # Mock all necessary layer versions
    mock_ocel.return_value = {"ocel_version": 1}
    mock_conformance.return_value = {"object_conformance_version": 1}
    mock_conf_sum.return_value = {"average_fitness": 0.85}
    mock_carb_latest.return_value = {"object_carbon_version": 1}
    mock_carb_sum.return_value = {"total_object_emissions": 8000.0}
    mock_carb_objs.return_value = []
    mock_interaction.return_value = {"object_interaction_version": 1}
    mock_simulation.return_value = {"simulation_version": 1}

    # 1. POST /calculate
    calc_res = client.post(f"/api/v1/carbon-fitness/{analysis.id}/calculate", headers=headers)
    assert calc_res.status_code == 200
    res_data = calc_res.json()
    assert res_data["fitness_version"] == 1
    assert res_data["process_fitness"] == 0.85
    assert res_data["carbon_fitness"] == 0.20
    assert res_data["sustainability_fitness"] == round(0.6 * 0.85 + 0.4 * 0.20, 2)
    assert res_data["carbon_budget_kg"] == 10000.0
    assert res_data["actual_emissions_kg"] == 8000.0
    assert "snapshot_hash" in res_data
    assert "snapshot_timestamp" in res_data
    
    # Verify lineage references
    assert res_data["source_reference_model_version"] == 1
    assert res_data["source_ocel_version"] == 1
    assert res_data["source_conformance_version"] == 1
    assert res_data["source_carbon_version"] == 1
    assert res_data["source_interaction_version"] == 1
    assert res_data["source_simulation_version"] == 1
    assert res_data["source_interoperability_version"] == 1

    # 2. GET /latest
    latest_res = client.get(f"/api/v1/carbon-fitness/{analysis.id}", headers=headers)
    assert latest_res.status_code == 200
    assert latest_res.json()["snapshot_hash"] == res_data["snapshot_hash"]

    # 3. GET /version/1
    ver_res = client.get(f"/api/v1/carbon-fitness/{analysis.id}/version/1", headers=headers)
    assert ver_res.status_code == 200
    assert ver_res.json()["snapshot_hash"] == res_data["snapshot_hash"]

    # 4. Generate another calculate to test version increment and history newest-first
    calc_res2 = client.post(f"/api/v1/carbon-fitness/{analysis.id}/calculate", headers=headers)
    assert calc_res2.status_code == 200
    assert calc_res2.json()["fitness_version"] == 2

    # 5. GET /history
    hist_res = client.get(f"/api/v1/carbon-fitness/{analysis.id}/history", headers=headers)
    assert hist_res.status_code == 200
    history = hist_res.json()
    assert len(history) == 2
    assert history[0]["fitness_version"] == 2
    assert history[1]["fitness_version"] == 1
    
    # Immutability verification: Version 1 details remained unchanged
    assert history[1]["snapshot_hash"] == res_data["snapshot_hash"]
    assert history[1]["snapshot_timestamp"] == res_data["snapshot_timestamp"]

    # 6. GET /summary
    sum_res = client.get(f"/api/v1/carbon-fitness/{analysis.id}/summary", headers=headers)
    assert sum_res.status_code == 200
    summary = sum_res.json()
    assert summary["process_fitness"] == 0.85
    assert summary["carbon_fitness"] == 0.20
    assert summary["sustainability_fitness"] == round(0.6 * 0.85 + 0.4 * 0.20, 2)
    assert "violation_count" in summary

    # 7. GET /violations
    viol_res = client.get(f"/api/v1/carbon-fitness/{analysis.id}/violations", headers=headers)
    assert viol_res.status_code == 200
    assert isinstance(viol_res.json(), list)

    db.close()
