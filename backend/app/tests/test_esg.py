import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from uuid import uuid4, UUID
from datetime import datetime, timezone
from fastapi import HTTPException
from app.core.database import Base
from app.models.models import User, Organization, Workspace, Project, EsgFramework
from app.services.esg_kpi_service import EsgKpiService
from app.services.esg_scoring_service import EsgScoringService
from app.services.esg_evidence_service import EsgEvidenceService
from app.services.esg_framework_service import EsgFrameworkService

SQLALCHEMY_DATABASE_URL = "sqlite:///./test_esg.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="module")
def db_session():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

def test_esg_intelligence_lifecycle(db_session):
    # 1. Seed Seed Organizations, Users, Workspaces, and Projects
    org = Organization(id=uuid4(), name="ESG Corp")
    db_session.add(org)
    db_session.commit()

    user = User(id=uuid4(), email="esg_admin@company.com", hashed_password="hashed_password", is_active=True)
    db_session.add(user)
    db_session.commit()

    workspace = Workspace(id=uuid4(), organization_id=org.id, name="Corporate Workspace")
    db_session.add(workspace)
    db_session.commit()

    project = Project(id=uuid4(), workspace_id=workspace.id, name="FY26 Audit")
    db_session.add(project)
    db_session.commit()

    # Instantiate services
    kpi_service = EsgKpiService(db_session)
    scoring_service = EsgScoringService(db_session)
    evidence_service = EsgEvidenceService(db_session)
    framework_service = EsgFrameworkService(db_session)

    # 2. Test ESG KPI Lifecycle
    kpi_payload = {
        "kpi_code": "ENV-CO2-S1",
        "version": 1,
        "name": "Scope 1 Direct Emissions",
        "category": "Environmental",
        "unit": "tCO2e",
        "source_type": "automated_process",
        "calculation_method": {"target": 1000.0, "direction": "minimize"},
        "effective_from": "2026-01-01T00:00:00Z"
    }

    # Create Definition
    kpi_def_1 = kpi_service.create_kpi_definition(org.id, user.id, kpi_payload)
    assert kpi_def_1.kpi_code == "ENV-CO2-S1"
    assert kpi_def_1.version == 1
    assert kpi_def_1.is_active is True

    # Validate version uniqueness constraint
    with pytest.raises(HTTPException) as excinfo:
        kpi_service.create_kpi_definition(org.id, user.id, kpi_payload)
    assert excinfo.value.status_code == 400

    # Create v2 definition with parent validation
    kpi_payload_v2 = kpi_payload.copy()
    kpi_payload_v2["version"] = 2
    kpi_payload_v2["parent_kpi_id"] = kpi_def_1.id
    kpi_payload_v2["effective_from"] = "2027-01-01T00:00:00Z"

    kpi_def_2 = kpi_service.create_kpi_definition(org.id, user.id, kpi_payload_v2)
    assert kpi_def_2.version == 2
    assert kpi_def_2.parent_kpi_id == kpi_def_1.id

    # Create Social KPI for completeness check
    soc_payload = {
        "kpi_code": "SOC-DIV-GE",
        "version": 1,
        "name": "Gender Diversity Ratio",
        "category": "Social",
        "unit": "%",
        "source_type": "manual_entry",
        "calculation_method": {"target": 40.0, "direction": "maximize"},
        "effective_from": "2026-01-01T00:00:00Z"
    }
    kpi_soc = kpi_service.create_kpi_definition(org.id, user.id, soc_payload)

    # 3. Test ESG Framework and Mappings
    framework = framework_service.create_framework({
        "framework_name": "BRSR",
        "framework_version": "2026",
        "description": "Business Responsibility and Sustainability Reporting"
    })
    assert framework.framework_name == "BRSR"

    mapping = framework_service.create_mapping({
        "framework_id": framework.id,
        "kpi_definition_id": kpi_def_1.id,
        "framework_section": "Section C",
        "framework_principle": "Principle 6",
        "framework_question": "Essential-Q5",
        "reporting_category": "Essential Indicators"
    })
    assert mapping.framework_section == "Section C"

    # Retrieve mapping
    framework_mappings = framework_service.retrieve_kpi_mappings_for_framework("BRSR")
    assert len(framework_mappings) == 1
    assert framework_mappings[0].framework_question == "Essential-Q5"

    # 4. Record KPI Values (Manual and Calculated)
    # Env KPI recorded value: 1200 tCO2e (Target minimize: 1000.0) -> Normalization should be: 100 - (200 / 1000) * 100 = 80
    val_payload = {
        "kpi_definition_id": kpi_def_1.id,
        "workspace_id": workspace.id,
        "project_id": project.id,
        "period": "2026-Q1",
        "value": 1200.0,
        "is_manual": False
    }
    kpi_val_1 = kpi_service.record_kpi_value(org.id, user.id, val_payload)
    assert kpi_val_1.value == 1200.0

    # 5. Test ESG Evidence and Lineage Tracking
    evidence_payload = {
        "kpi_value_id": kpi_val_1.id,
        "source_description": "Scope 1 calculations from Carbon Attribution engine",
        "source_entity_type": "carbon_attribution",
        "source_entity_id": uuid4(),
        "cryptographic_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b",
        "calculation_steps": {"sum_direct_emissions": 1200.0},
        "lineage_path": {
            "dataset_id": str(uuid4()),
            "process_analysis_id": str(uuid4()),
            "carbon_attribution_id": str(uuid4())
        }
    }
    evidence = evidence_service.register_evidence(org.id, user.id, evidence_payload)
    assert evidence.source_entity_type == "carbon_attribution"

    # Verify cryptographic hash check
    verify_res = evidence_service.verify_evidence(kpi_val_1.id, org.id)
    assert verify_res["status"] == "verified"
    assert verify_res["cryptographic_hash"] == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b"

    # Lineage Retrieval
    lineage = evidence_service.get_lineage_path(kpi_val_1.id, org.id)
    assert "dataset_id" in lineage["lineage_path"]

    # 6. Test Scoring Profile Configuration
    # Incorrect weights test (must sum to exactly 1.0)
    with pytest.raises(HTTPException) as excinfo:
        scoring_service.configure_scoring_profile(org.id, user.id, {
            "name": "Invalid Weight Profile",
            "environmental_weight": 0.5,
            "social_weight": 0.5,
            "governance_weight": 0.5
        })
    assert excinfo.value.status_code == 400

    # Valid profile config
    profile = scoring_service.configure_scoring_profile(org.id, user.id, {
        "name": "Manufacturing Standard Profile",
        "environmental_weight": 0.5, # 50%
        "social_weight": 0.3,        # 30%
        "governance_weight": 0.2,    # 20%
        "kpi_weights": {
            "ENV-CO2-S1": 1.0,
            "SOC-DIV-GE": 1.0
        }
    })
    assert profile.environmental_weight == 0.5

    # 7. Run scoring engine calculations
    # Env value: 1200.0 (Target minimize: 1000.0) -> Score = 80.0
    # Social value is missing (Total active KPIs: 3 -> ENV-CO2-S1, ENV-CO2-S1 v2, SOC-DIV-GE)
    # Wait: kpi_def_2 (ENV-CO2-S1 v2) is active, kpi_def_1 (ENV-CO2-S1 v1) is active, kpi_soc (SOC-DIV-GE) is active.
    # Total active definition count = 3. Recorded value only for kpi_def_1 -> present count = 1.
    # Completeness = (1 / 3) * 100 = 33.33%
    # Env score: present KPI is ENV-CO2-S1 v1 (Score = 80.0), missing is v2 (Score = 0.0). Weighted average: (80*1 + 0*1)/2 = 40.0.
    # Social score: SOC-DIV-GE is missing -> 0.0.
    # Gov score: no active KPIs -> 0.0.
    # Raw rollup score: (40.0 * 0.5) + (0.0 * 0.3) + (0.0 * 0.2) = 20.0
    # Overall score with completeness penalty: 20.0 * (1/3) = 6.67
    esg_score = scoring_service.calculate_esg_score(workspace.id, "2026-Q1", org.id, user.id)
    assert esg_score.overall_score > 0.0
    assert esg_score.environmental_score == 40.0
    assert esg_score.completeness_score == pytest.approx(100.0 / 3.0)
