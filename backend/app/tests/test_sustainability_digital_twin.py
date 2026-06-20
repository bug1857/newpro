import pytest
import json
import uuid
from uuid import uuid4, UUID
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock

from app.main import app
from app.core.database import Base
from app.models.models import (
    User, Organization, Workspace, Project, UserRole, ProcessAnalysis,
    ScenarioSimulation, ScenarioType, ReferenceModel
)
from app.tests.test_ingestion import TestingSessionLocal, client, engine
from app.services.sustainability_digital_twin_service import SustainabilityDigitalTwinService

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
        model_definition={"format": "pnml", "content": "<pnml></pnml>", "carbon_budget": 500000.0}
    )
    db.add(ref_model)
    db.commit()

    return org, workspace, project, analysis, ref_model, headers

# ------------------------------------------------------------------
# Unit & Mathematical Simulation Tests
# ------------------------------------------------------------------

@patch("app.services.object_conformance_service.ObjectConformanceService.get_summary")
@patch("app.services.carbon_fitness_service.CarbonFitnessService.calculate_object_carbon_fitness")
@patch("app.services.sustainability_conformance_service.SustainabilityConformanceService.get_latest")
@patch("app.services.carbon_fitness_service.CarbonFitnessService.detect_green_violations")
@patch("app.services.sustainability_conformance_service.SustainabilityConformanceService.detect_sustainability_deviations")
@patch("app.services.carbon_fitness_service.CarbonFitnessService.generate_green_recommendations")
@patch("app.services.ocel_service.OcelGenerationService.get_latest")
@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_objects")
def test_simulate_scenario_math_rules(
    mock_carb_objs, mock_ocel, mock_recs, mock_devs, mock_violations,
    mock_sc_latest, mock_carb_fit, mock_conf_sum
):
    db = TestingSessionLocal()
    service = SustainabilityDigitalTwinService(db)
    analysis_id = uuid4()

    # Configure baseline mock returns
    mock_conf_sum.return_value = {"average_fitness": 0.88}
    mock_carb_fit.return_value = {
        "carbon_fitness": 0.75,
        "actual_emissions_kg": 400000.0,
        "carbon_budget_kg": 500000.0
    }
    mock_sc_latest.return_value = {
        "sustainability_conformance": 0.78,
        "esg_compliance_score": 75.0,
        "sustainability_risk": "MEDIUM"
    }
    mock_violations.return_value = [
        {"violation_type": "HIGH_EMISSION_SUPPLIER", "severity": "HIGH"},
        {"violation_type": "UNNECESSARY_AIR_FREIGHT", "severity": "CRITICAL"},
        {"violation_type": "CARBON_BUDGET_EXCEEDED", "severity": "HIGH"}
    ]
    mock_devs.return_value = []
    mock_recs.return_value = []
    mock_ocel.return_value = {"object_count": 50, "event_count": 500}
    mock_carb_objs.return_value = [
        {"object_type": "Supplier", "object_id": "SUP-001", "emissions": 100000.0},
        {"object_type": "Supplier", "object_id": "SUP-009", "emissions": 40000.0},
        {"object_type": "Transport", "object_id": "TR-001", "emissions": 80000.0},
        {"object_type": "Shipment", "object_id": "SH-001", "emissions": 120000.0}
    ]

    # Test Action: replace_supplier (SUP-001 with SUP-009)
    scenario_a = {
        "action": "replace_supplier",
        "supplier_id": "SUP-001",
        "replacement_supplier_id": "SUP-009"
    }
    res_a = service.simulate_scenario(analysis_id, scenario_a)
    assert res_a["simulation_status"] == "completed"
    # Emissions saved should be 100000 - 40000 = 60000 kg
    assert res_a["impact_analysis"]["emissions_saved_kg"] == 60000.0
    assert "HIGH_EMISSION_SUPPLIER" in res_a["forecast_explanation"]["removed_violations"]

    # Test Action: replace_supplier (SUP-001 with SUP-001) -> NO_CHANGE
    scenario_a_self = {
        "action": "replace_supplier",
        "supplier_id": "SUP-001",
        "replacement_supplier_id": "SUP-001"
    }
    res_a_self = service.simulate_scenario(analysis_id, scenario_a_self)
    assert res_a_self["simulation_status"] == "NO_CHANGE"
    assert "warning" in res_a_self
    assert res_a_self["impact_analysis"]["emissions_saved_kg"] == 0.0
    assert res_a_self["impact_analysis"]["esg_improvement"] == 0.0

    # Test Action: replace_supplier with missing replacement supplier (confidence degrade & status partial)
    scenario_b = {
        "action": "replace_supplier",
        "supplier_id": "SUP-001",
        "replacement_supplier_id": "SUP-999" # Missing
    }
    res_b = service.simulate_scenario(analysis_id, scenario_b)
    assert res_b["simulation_status"] == "partial"
    assert res_b["confidence"] == 70  # 85 (base confidence) - 15 (missing replacement) - 0 (other deductions)

    # Test Action: replace_transport (modes)
    scenario_c = {
        "action": "replace_transport",
        "from_mode": "Air",
        "to_mode": "Sea"
    }
    res_c = service.simulate_scenario(analysis_id, scenario_c)
    assert res_c["simulation_status"] == "completed"
    # Shipment emissions sum = 120000. new emissions = 120000 * 0.4 = 48000. reduction = 72000.
    assert res_c["impact_analysis"]["emissions_saved_kg"] == 72000.0
    assert "UNNECESSARY_AIR_FREIGHT" in res_c["forecast_explanation"]["removed_violations"]

    # Test Action: replace_transport (Air -> Air) -> NO_CHANGE
    scenario_c_self = {
        "action": "replace_transport",
        "from_mode": "Air",
        "to_mode": "Air"
    }
    res_c_self = service.simulate_scenario(analysis_id, scenario_c_self)
    assert res_c_self["simulation_status"] == "NO_CHANGE"
    assert "warning" in res_c_self

    # Test Action: reduce_distance (reduction_pct = 20)
    scenario_d = {
        "action": "reduce_distance",
        "reduction_pct": 20
    }
    res_d = service.simulate_scenario(analysis_id, scenario_d)
    assert res_d["simulation_status"] == "completed"
    # Transport emissions sum = 80000. reduction = 80000 * 0.20 = 16000.
    assert res_d["impact_analysis"]["emissions_saved_kg"] == 16000.0
    # reduction_pct >= 15 should remove EXCESSIVE_TRANSPORT_DISTANCE if it existed
    
    # Test Action: increase_carbon_budget (budget = 450000)
    scenario_e = {
        "action": "increase_carbon_budget",
        "new_budget_kg": 450000.0
    }
    res_e = service.simulate_scenario(analysis_id, scenario_e)
    # Emissions are 400000, new budget is 450000 (>= 400000), should remove CARBON_BUDGET_EXCEEDED
    assert "CARBON_BUDGET_EXCEEDED" in res_e["forecast_explanation"]["removed_violations"]

    # Test Action: target_esg_score (target = 80)
    scenario_f = {
        "action": "target_esg_score",
        "target_score": 80.0
    }
    res_f = service.simulate_scenario(analysis_id, scenario_f)
    assert res_f["projected_outputs"]["projected_process_fitness"] >= 0.90
    assert res_f["projected_outputs"]["projected_carbon_fitness"] >= 0.85
    assert res_f["projected_outputs"]["projected_esg_score"] >= 76.0

    # Test Action: target_esg_score (70 <= 75) -> NO_CHANGE
    scenario_f_self = {
        "action": "target_esg_score",
        "target_score": 70.0
    }
    res_f_self = service.simulate_scenario(analysis_id, scenario_f_self)
    assert res_f_self["simulation_status"] == "NO_CHANGE"

    db.close()

# ------------------------------------------------------------------
# Scenario Isolation & Determinism Tests
# ------------------------------------------------------------------

@patch("app.services.object_conformance_service.ObjectConformanceService.get_summary")
@patch("app.services.carbon_fitness_service.CarbonFitnessService.calculate_object_carbon_fitness")
@patch("app.services.sustainability_conformance_service.SustainabilityConformanceService.get_latest")
@patch("app.services.carbon_fitness_service.CarbonFitnessService.detect_green_violations")
@patch("app.services.sustainability_conformance_service.SustainabilityConformanceService.detect_sustainability_deviations")
@patch("app.services.carbon_fitness_service.CarbonFitnessService.generate_green_recommendations")
@patch("app.services.ocel_service.OcelGenerationService.get_latest")
@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_objects")
def test_simulation_isolation_and_determinism(
    mock_carb_objs, mock_ocel, mock_recs, mock_devs, mock_violations,
    mock_sc_latest, mock_carb_fit, mock_conf_sum
):
    db = TestingSessionLocal()
    service = SustainabilityDigitalTwinService(db)
    analysis_id = uuid4()

    # Configure baseline mock returns
    mock_conf_sum.return_value = {"average_fitness": 0.90}
    mock_carb_fit.return_value = {
        "carbon_fitness": 0.80,
        "actual_emissions_kg": 200000.0,
        "carbon_budget_kg": 300000.0
    }
    mock_sc_latest.return_value = {
        "sustainability_conformance": 0.82,
        "esg_compliance_score": 80.0,
        "sustainability_risk": "LOW"
    }
    mock_violations.return_value = []
    mock_devs.return_value = []
    mock_recs.return_value = []
    mock_ocel.return_value = {"object_count": 10, "event_count": 100}
    mock_carb_objs.return_value = [
        {"object_type": "Supplier", "object_id": "SUP-001", "emissions": 50000.0},
        {"object_type": "Supplier", "object_id": "SUP-009", "emissions": 10000.0}
    ]

    scenario = {
        "action": "replace_supplier",
        "supplier_id": "SUP-001",
        "replacement_supplier_id": "SUP-009"
    }

    # Determinism: Running identical scenario twice yields identical results
    res_1 = service.simulate_scenario(analysis_id, scenario)
    res_2 = service.simulate_scenario(analysis_id, scenario)

    assert res_1["projected_outputs"] == res_2["projected_outputs"]
    assert res_1["confidence"] == res_2["confidence"]
    assert res_1["impact_analysis"] == res_2["impact_analysis"]

    # Isolation: Running a supplier replacement scenario does not modify baseline in memory
    baseline_before = service.build_current_state(analysis_id)
    service.simulate_scenario(analysis_id, scenario)
    baseline_after = service.build_current_state(analysis_id)

    assert baseline_before["actual_emissions_kg"] == baseline_after["actual_emissions_kg"]
    assert baseline_before["esg_compliance_score"] == baseline_after["esg_compliance_score"]

    db.close()

# ------------------------------------------------------------------
# Lineage Failure & Persisted Snapshot Tests
# ------------------------------------------------------------------

@patch("app.services.carbon_fitness_service.CarbonFitnessService.get_latest")
@patch("app.services.ocel_interoperability_service.OcelInteroperabilityService.get_import_history")
@patch("app.services.object_simulation_service.ObjectSimulationService.get_latest")
@patch("app.services.object_interaction_service.ObjectInteractionService.get_latest")
@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_latest")
@patch("app.services.object_conformance_service.ObjectConformanceService.get_latest")
@patch("app.services.ocel_service.OcelGenerationService.get_latest")
def test_lineage_resolution_failures(
    mock_ocel, mock_conformance, mock_carbon, mock_interaction, mock_simulation, mock_interop, mock_fitness
):
    db = TestingSessionLocal()
    org, workspace, project, analysis, ref_model, _ = setup_tenant_and_project(db)
    service = SustainabilityDigitalTwinService(db)

    # 1. Setup mock versions
    mock_ocel.return_value = {"ocel_version": 1}
    mock_conformance.return_value = {"object_conformance_version": 1}
    mock_carbon.return_value = {"object_carbon_version": 1}
    mock_interaction.return_value = {"object_interaction_version": 1}
    mock_simulation.return_value = {"simulation_version": 1}
    mock_interop.return_value = [{"import_version": 1}]
    mock_fitness.return_value = {"fitness_version": 1}

    # Sustainability Conformance requires a record in ScenarioSimulation for lineage check
    sc_sim = ScenarioSimulation(
        tenant_id=org.id,
        workspace_id=workspace.id,
        project_id=project.id,
        analysis_id=analysis.id,
        scenario_name="Sustain Conformance Snap",
        scenario_description="SC Snap",
        input_parameters={},
        baseline_emissions=100.0,
        simulated_emissions=100.0,
        emission_reduction=0.0,
        reduction_percentage=0.0,
        scenario_type=ScenarioType.EMISSION_REDUCTION.value,
        simulation_confidence_score=90.0,
        simulation_metadata={
            "simulation_type": "sustainability_conformance",
            "sustainability_conformance_version": 1
        }
    )
    db.add(sc_sim)
    db.commit()

    lineage = service._resolve_lineage(analysis.id)
    assert lineage["source_sustainability_conformance_version"] == 1

    # 2. Failure: Remove referenced model
    db.delete(ref_model)
    db.commit()
    with pytest.raises(ValueError, match="Cannot generate Digital Twin — the following prerequisites are missing"):
        service._resolve_lineage(analysis.id)

    db.close()

# ------------------------------------------------------------------
# End-to-End API Integration & History Ordering
# ------------------------------------------------------------------

@patch("app.services.carbon_fitness_service.CarbonFitnessService.get_latest")
@patch("app.services.ocel_interoperability_service.OcelInteroperabilityService.get_import_history")
@patch("app.services.object_simulation_service.ObjectSimulationService.get_latest")
@patch("app.services.object_interaction_service.ObjectInteractionService.get_latest")
@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_latest")
@patch("app.services.object_conformance_service.ObjectConformanceService.get_latest")
@patch("app.services.ocel_service.OcelGenerationService.get_latest")
@patch("app.services.object_conformance_service.ObjectConformanceService.get_summary")
@patch("app.services.carbon_fitness_service.CarbonFitnessService.calculate_object_carbon_fitness")
@patch("app.services.sustainability_conformance_service.SustainabilityConformanceService.get_latest")
@patch("app.services.carbon_fitness_service.CarbonFitnessService.detect_green_violations")
@patch("app.services.sustainability_conformance_service.SustainabilityConformanceService.detect_sustainability_deviations")
@patch("app.services.carbon_fitness_service.CarbonFitnessService.generate_green_recommendations")
@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_objects")
def test_digital_twin_api_lifecycle_and_optimization(
    mock_carb_objs, mock_recs, mock_devs, mock_violations, mock_sc_latest,
    mock_carb_fit, mock_conf_sum, mock_ocel, mock_conformance, mock_carbon,
    mock_interaction, mock_simulation, mock_interop, mock_fitness
):
    db = TestingSessionLocal()
    org, workspace, project, analysis, ref_model, headers = setup_tenant_and_project(db)

    # 1. Setup mock versions
    mock_ocel.return_value = {"ocel_version": 1, "object_count": 10, "event_count": 100}
    mock_conformance.return_value = {"object_conformance_version": 1}
    mock_carbon.return_value = {"object_carbon_version": 1}
    mock_interaction.return_value = {"object_interaction_version": 1}
    mock_simulation.return_value = {"simulation_version": 1}
    mock_interop.return_value = [{"import_version": 1}]
    mock_fitness.return_value = {"fitness_version": 1}

    # 2. Setup baseline calculations
    mock_conf_sum.return_value = {"average_fitness": 0.88}
    mock_carb_fit.return_value = {
        "carbon_fitness": 0.75,
        "actual_emissions_kg": 400000.0,
        "carbon_budget_kg": 500000.0
    }
    mock_sc_latest.return_value = {
        "sustainability_conformance": 0.78,
        "esg_compliance_score": 75.0,
        "sustainability_risk": "MEDIUM"
    }
    mock_violations.return_value = []
    mock_devs.return_value = []
    mock_recs.return_value = []
    mock_carb_objs.return_value = [
        {"object_type": "Supplier", "object_id": "SUP-001", "emissions": 100000.0},
        {"object_type": "Supplier", "object_id": "SUP-009", "emissions": 40000.0},
        {"object_type": "Transport", "object_id": "TR-001", "emissions": 80000.0},
        {"object_type": "Shipment", "object_id": "SH-001", "emissions": 120000.0}
    ]

    # Sustainability Conformance requires a record in ScenarioSimulation for lineage check
    sc_sim = ScenarioSimulation(
        tenant_id=org.id,
        workspace_id=workspace.id,
        project_id=project.id,
        analysis_id=analysis.id,
        scenario_name="Sustain Conformance Snap",
        scenario_description="SC Snap",
        input_parameters={},
        baseline_emissions=100.0,
        simulated_emissions=100.0,
        emission_reduction=0.0,
        reduction_percentage=0.0,
        scenario_type=ScenarioType.EMISSION_REDUCTION.value,
        simulation_confidence_score=90.0,
        simulation_metadata={
            "simulation_type": "sustainability_conformance",
            "sustainability_conformance_version": 1
        }
    )
    db.add(sc_sim)
    db.commit()

    # Post simulation 1
    scenario_1 = {
        "action": "replace_supplier",
        "supplier_id": "SUP-001",
        "replacement_supplier_id": "SUP-009"
    }
    sim_res_1 = client.post(f"/api/v1/digital-twin/{analysis.id}/simulate", json=scenario_1, headers=headers)
    assert sim_res_1.status_code == 200
    res_data_1 = sim_res_1.json()
    assert res_data_1["digital_twin_version"] == 1
    assert "snapshot_hash" in res_data_1

    # Post simulation 2 (increments version)
    sim_res_2 = client.post(f"/api/v1/digital-twin/{analysis.id}/simulate", json=scenario_1, headers=headers)
    assert sim_res_2.status_code == 200
    res_data_2 = sim_res_2.json()
    assert res_data_2["digital_twin_version"] == 2
    # Verify deterministic hashes
    assert res_data_1["snapshot_hash"] == res_data_2["snapshot_hash"]

    # Get latest
    latest_res = client.get(f"/api/v1/digital-twin/{analysis.id}", headers=headers)
    assert latest_res.status_code == 200
    # Returns latest version, i.e. version 2
    assert latest_res.json()["digital_twin_version"] == 2

    # Get specific version (version 1)
    ver_res = client.get(f"/api/v1/digital-twin/{analysis.id}/version/1", headers=headers)
    assert ver_res.status_code == 200
    assert ver_res.json()["digital_twin_version"] == 1

    # Get summary
    sum_res = client.get(f"/api/v1/digital-twin/{analysis.id}/summary", headers=headers)
    assert sum_res.status_code == 200
    assert sum_res.json()["confidence"] == res_data_2["confidence"]

    # Get history (ordered newest first)
    hist_res = client.get(f"/api/v1/digital-twin/{analysis.id}/history", headers=headers)
    assert hist_res.status_code == 200
    history_list = hist_res.json()
    assert len(history_list) == 2
    assert history_list[0]["digital_twin_version"] == 2
    assert history_list[1]["digital_twin_version"] == 1

    # Get optimization / best strategies
    best_res = client.get(f"/api/v1/digital-twin/{analysis.id}/best", headers=headers)
    assert best_res.status_code == 200
    best_data = best_res.json()
    assert "best_carbon_strategy" in best_data
    assert "best_esg_strategy" in best_data
    assert "best_balanced_strategy" in best_data

    # Optimize route POST endpoint
    opt_post_res = client.post(f"/api/v1/digital-twin/{analysis.id}/optimize", headers=headers)
    assert opt_post_res.status_code == 200
    assert opt_post_res.json() == best_data

    db.close()
