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
    ScenarioSimulation, ScenarioType, ReferenceModel
)
from app.tests.test_ingestion import TestingSessionLocal, client, engine
from app.services.sustainability_conformance_service import SustainabilityConformanceService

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
# Math & Penalty Tests
# ------------------------------------------------------------------

@patch("app.services.carbon_fitness_service.CarbonFitnessService.detect_green_violations")
@patch("app.services.carbon_fitness_service.CarbonFitnessService.calculate_object_carbon_fitness")
@patch("app.services.object_conformance_service.ObjectConformanceService.get_summary")
def test_sustainability_conformance_math_and_penalty_cap(mock_conf_sum, mock_carb_fit, mock_violations):
    db = TestingSessionLocal()
    service = SustainabilityConformanceService(db)
    analysis_id = uuid4()

    # Case 1: Process fitness = 0.90, Carbon fitness = 0.80. Base = 0.6 * 0.90 + 0.4 * 0.80 = 0.86
    # No violations. Score should be 0.86
    mock_conf_sum.return_value = {"average_fitness": 0.90}
    mock_carb_fit.return_value = {"carbon_fitness": 0.80}
    mock_violations.return_value = []

    score = service.calculate_sustainability_conformance(analysis_id)
    assert round(score, 4) == 0.86

    # Case 2: Process fitness = 0.90, Carbon fitness = 0.80. Base = 0.86
    # Violations: 1 CRITICAL (0.20), 2 HIGH (0.10 * 2 = 0.20), 1 MEDIUM (0.05), 2 LOW (0.02 * 2 = 0.04). Total penalty = 0.49
    # Score = 0.86 - 0.49 = 0.37
    mock_violations.return_value = [
        {"violation_type": "UNNECESSARY_AIR_FREIGHT", "severity": "CRITICAL"},
        {"violation_type": "CARBON_BUDGET_EXCEEDED", "severity": "HIGH"},
        {"violation_type": "HIGH_EMISSION_SUPPLIER", "severity": "HIGH"},
        {"violation_type": "HIGH_EMISSION_ROUTE", "severity": "MEDIUM"},
        {"violation_type": "EXCESSIVE_TRANSPORT_DISTANCE", "severity": "LOW"},
        {"violation_type": "EXCESSIVE_TRANSPORT_DISTANCE", "severity": "LOW"}
    ]
    score = service.calculate_sustainability_conformance(analysis_id)
    assert round(score, 4) == 0.37

    # Case 3: Penalties exceed cap (0.60).
    # 4 CRITICAL (0.20 * 4 = 0.80) -> Capped to 0.60
    # Score = 0.86 - 0.60 = 0.26
    mock_violations.return_value = [
        {"violation_type": "UNNECESSARY_AIR_FREIGHT", "severity": "CRITICAL"},
        {"violation_type": "UNNECESSARY_AIR_FREIGHT", "severity": "CRITICAL"},
        {"violation_type": "UNNECESSARY_AIR_FREIGHT", "severity": "CRITICAL"},
        {"violation_type": "UNNECESSARY_AIR_FREIGHT", "severity": "CRITICAL"}
    ]
    score = service.calculate_sustainability_conformance(analysis_id)
    assert round(score, 4) == 0.26

    db.close()

@patch("app.services.carbon_fitness_service.CarbonFitnessService.detect_green_violations")
@patch("app.services.carbon_fitness_service.CarbonFitnessService.calculate_object_carbon_fitness")
@patch("app.services.object_conformance_service.ObjectConformanceService.get_summary")
def test_esg_compliance_score(mock_conf_sum, mock_carb_fit, mock_violations):
    db = TestingSessionLocal()
    org, workspace, project, analysis, ref_model, _ = setup_tenant_and_project(db)
    service = SustainabilityConformanceService(db)

    from app.models.models import EsgScore
    esg_score = EsgScore(
        id=uuid4(),
        tenant_id=org.id,
        workspace_id=workspace.id,
        period="2026",
        scoring_profile_id=uuid4(),
        overall_score=82.0,
        environmental_score=80.0,
        social_score=80.0,
        governance_score=90.0,
        completeness_score=100.0,
        score_breakdown={},
        is_deleted=False,
        calculated_at=datetime.utcnow()
    )
    db.add(esg_score)
    db.commit()

    esg_score_val = service.calculate_esg_compliance_score(analysis.id)
    assert round(esg_score_val, 4) == 82.0

    db.close()

# ------------------------------------------------------------------
# Risk & Deviations Tests
# ------------------------------------------------------------------

@patch("app.services.sustainability_conformance_service.SustainabilityConformanceService.calculate_esg_compliance_score")
@patch("app.services.carbon_fitness_service.CarbonFitnessService.detect_green_violations")
@patch("app.services.sustainability_conformance_service.SustainabilityConformanceService.calculate_sustainability_conformance")
def test_classify_sustainability_risk(mock_score, mock_violations, mock_esg):
    db = TestingSessionLocal()
    service = SustainabilityConformanceService(db)
    analysis_id = uuid4()
    mock_esg.return_value = 85.0

    # Case 1: CRITICAL risk (has critical violation)
    mock_score.return_value = 0.90
    mock_violations.return_value = [{"severity": "CRITICAL"}]
    assert service.classify_sustainability_risk(analysis_id) == "CRITICAL"

    # Case 2: CRITICAL risk (score < 0.40)
    mock_score.return_value = 0.35
    mock_violations.return_value = []
    assert service.classify_sustainability_risk(analysis_id) == "CRITICAL"

    # Case 3: HIGH risk (score < 0.65 or len(violations) >= 3)
    mock_score.return_value = 0.70
    mock_violations.return_value = [
        {"severity": "MEDIUM"},
        {"severity": "MEDIUM"},
        {"severity": "LOW"}
    ]
    assert service.classify_sustainability_risk(analysis_id) == "HIGH"

    # Case 4: HIGH risk (score < 0.65)
    mock_score.return_value = 0.60
    mock_violations.return_value = []
    assert service.classify_sustainability_risk(analysis_id) == "HIGH"

    # Case 5: MEDIUM risk (score < 0.80 or len(violations) >= 1)
    mock_score.return_value = 0.85
    mock_violations.return_value = [{"severity": "LOW"}]
    assert service.classify_sustainability_risk(analysis_id) == "MEDIUM"

    # Case 6: LOW risk (score >= 0.80 and no violations)
    mock_score.return_value = 0.85
    mock_violations.return_value = []
    assert service.classify_sustainability_risk(analysis_id) == "LOW"

    db.close()

# ------------------------------------------------------------------
# Lineage Failure & Historical Reproducibility Tests
# ------------------------------------------------------------------

@patch("app.services.carbon_fitness_service.CarbonFitnessService.get_latest")
@patch("app.services.ocel_interoperability_service.OcelInteroperabilityService.get_import_history")
@patch("app.services.object_simulation_service.ObjectSimulationService.get_latest")
@patch("app.services.object_interaction_service.ObjectInteractionService.get_latest")
@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_latest")
@patch("app.services.object_conformance_service.ObjectConformanceService.get_latest")
@patch("app.services.ocel_service.OcelGenerationService.get_latest")
def test_lineage_resolution_failures(mock_ocel, mock_conformance, mock_carbon, mock_interaction, mock_simulation, mock_interop, mock_fitness):
    db = TestingSessionLocal()
    org, workspace, project, analysis, ref_model, _ = setup_tenant_and_project(db)
    service = SustainabilityConformanceService(db)

    # 1. Successful setup (all return versions)
    mock_ocel.return_value = {"ocel_version": 1}
    mock_conformance.return_value = {"object_conformance_version": 1}
    mock_carbon.return_value = {"object_carbon_version": 2}
    mock_interaction.return_value = {"object_interaction_version": 1}
    mock_simulation.return_value = {"simulation_version": 1}
    mock_interop.return_value = [{"import_version": 1}]
    mock_fitness.return_value = {"fitness_version": 1}

    lineage = service._resolve_lineage(analysis.id)
    assert lineage["source_reference_model_version"] == 1
    assert lineage["source_carbon_version"] == 2

    # 2. Failure Setup: Let Carbon Fitness Service fail (missing version)
    mock_fitness.return_value = {}
    with pytest.raises(ValueError, match="Cannot calculate Sustainability Conformance"):
        service._resolve_lineage(analysis.id)

    db.close()

@patch("app.services.carbon_fitness_service.CarbonFitnessService.get_latest")
@patch("app.services.ocel_interoperability_service.OcelInteroperabilityService.get_import_history")
@patch("app.services.object_simulation_service.ObjectSimulationService.get_latest")
@patch("app.services.object_interaction_service.ObjectInteractionService.get_latest")
@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_latest")
@patch("app.services.object_conformance_service.ObjectConformanceService.get_latest")
@patch("app.services.ocel_service.OcelGenerationService.get_latest")
@patch("app.services.carbon_fitness_service.CarbonFitnessService.detect_green_violations")
@patch("app.services.carbon_fitness_service.CarbonFitnessService.calculate_object_carbon_fitness")
@patch("app.services.object_conformance_service.ObjectConformanceService.get_summary")
def test_historical_snapshot_reproducibility(
    mock_conf_sum, mock_carb_fit, mock_violations,
    mock_ocel, mock_conformance, mock_carbon, mock_interaction, mock_simulation, mock_interop, mock_fitness
):
    db = TestingSessionLocal()
    org, workspace, project, analysis, ref_model, _ = setup_tenant_and_project(db)
    service = SustainabilityConformanceService(db)

    # 1. Setup mock versions
    mock_ocel.return_value = {"ocel_version": 1}
    mock_conformance.return_value = {"object_conformance_version": 1}
    mock_carbon.return_value = {"object_carbon_version": 1}
    mock_interaction.return_value = {"object_interaction_version": 1}
    mock_simulation.return_value = {"simulation_version": 1}
    mock_interop.return_value = [{"import_version": 1}]
    mock_fitness.return_value = {"fitness_version": 1}

    # 2. Setup mock calculations
    mock_conf_sum.return_value = {"average_fitness": 0.85}
    mock_carb_fit.return_value = {"carbon_fitness": 0.75}
    mock_violations.return_value = [
        {"violation_type": "HIGH_EMISSION_SUPPLIER", "severity": "MEDIUM"}
    ]

    # Generate version 1 and version 2 with different times
    with patch("app.services.sustainability_conformance_service.datetime") as mock_dt:
        from datetime import datetime, timezone
        mock_dt.now.side_effect = [
            datetime(2026, 6, 17, 12, 0, 0, tzinfo=timezone.utc),
            datetime(2026, 6, 17, 12, 0, 5, tzinfo=timezone.utc)
        ]
        v1 = service.generate_and_persist(analysis.id)
        # Generate version 2 with identical inputs but different mocked time
        v2 = service.generate_and_persist(analysis.id)

    # Verify identical core metrics & deterministic hashing
    assert v1["sustainability_conformance"] == v2["sustainability_conformance"]
    assert v1["esg_compliance_score"] == v2["esg_compliance_score"]
    assert v1["sustainability_risk"] == v2["sustainability_risk"]
    assert v1["deviations"] == v2["deviations"]
    assert v1["snapshot_hash"] == v2["snapshot_hash"]

    # Verify only version and timestamp differ
    assert v1["sustainability_conformance_version"] == 1
    assert v2["sustainability_conformance_version"] == 2
    assert v1["snapshot_timestamp"] != v2["snapshot_timestamp"]

    db.close()

# ------------------------------------------------------------------
# End-to-End API Integration
# ------------------------------------------------------------------

@patch("app.services.carbon_fitness_service.CarbonFitnessService.get_latest")
@patch("app.services.ocel_interoperability_service.OcelInteroperabilityService.get_import_history")
@patch("app.services.object_simulation_service.ObjectSimulationService.get_latest")
@patch("app.services.object_interaction_service.ObjectInteractionService.get_latest")
@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_objects")
@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_summary")
@patch("app.services.object_carbon_service.ObjectCarbonAttributionService.get_latest")
@patch("app.services.object_conformance_service.ObjectConformanceService.get_summary")
@patch("app.services.object_conformance_service.ObjectConformanceService.get_latest")
@patch("app.services.ocel_service.OcelGenerationService.get_latest")
def test_sustainability_conformance_api_lifecycle(
    mock_ocel, mock_conformance, mock_conf_sum, mock_carb_latest, mock_carb_sum, mock_carb_objs,
    mock_interaction, mock_simulation, mock_interop, mock_fitness
):
    db = TestingSessionLocal()
    org, workspace, project, analysis, ref_model, headers = setup_tenant_and_project(db)

    # 1. Setup mock versions
    mock_ocel.return_value = {"ocel_version": 1}
    mock_conformance.return_value = {"object_conformance_version": 1}
    mock_conf_sum.return_value = {"average_fitness": 0.85}
    mock_carb_latest.return_value = {"object_carbon_version": 1}
    mock_carb_sum.return_value = {"total_object_emissions": 8000.0}
    mock_carb_objs.return_value = [{"violation_type": "HIGH_EMISSION_SUPPLIER", "severity": "MEDIUM"}]
    mock_interaction.return_value = {"object_interaction_version": 1}
    mock_simulation.return_value = {"simulation_version": 1}
    mock_interop.return_value = [{"import_version": 1}]
    mock_fitness.return_value = {"fitness_version": 1}

    # Post calculation
    calc_res = client.post(f"/api/v1/sustainability-conformance/{analysis.id}/calculate", headers=headers)
    assert calc_res.status_code == 200
    res_data = calc_res.json()
    assert res_data["sustainability_conformance_version"] == 1
    assert "snapshot_hash" in res_data
    assert "snapshot_timestamp" in res_data
    
    # Get latest
    latest_res = client.get(f"/api/v1/sustainability-conformance/{analysis.id}", headers=headers)
    assert latest_res.status_code == 200
    assert latest_res.json()["snapshot_hash"] == res_data["snapshot_hash"]

    # Get specific version
    ver_res = client.get(f"/api/v1/sustainability-conformance/{analysis.id}/version/1", headers=headers)
    assert ver_res.status_code == 200
    assert ver_res.json()["snapshot_hash"] == res_data["snapshot_hash"]

    # Get deviations
    dev_res = client.get(f"/api/v1/sustainability-conformance/{analysis.id}/deviations", headers=headers)
    assert dev_res.status_code == 200
    assert len(dev_res.json()) > 0

    # Get summary
    sum_res = client.get(f"/api/v1/sustainability-conformance/{analysis.id}/summary", headers=headers)
    assert sum_res.status_code == 200
    assert sum_res.json()["sustainability_conformance"] == res_data["sustainability_conformance"]

    # Get history
    hist_res = client.get(f"/api/v1/sustainability-conformance/{analysis.id}/history", headers=headers)
    assert hist_res.status_code == 200
    assert len(hist_res.json()) == 1

    db.close()
