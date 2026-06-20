import pytest
from fastapi.testclient import TestClient
from uuid import uuid4, UUID
from datetime import datetime, timezone

from app.main import app
from app.core.database import Base, get_db
from app.models.models import (
    User, Organization, Workspace, Project, UserRole, 
    EsgFramework, FrameworkMapping, EsgEvidence, EsgKpiValue, AuditLog
)
from app.tests.test_ingestion import TestingSessionLocal, client, engine

@pytest.fixture(autouse=True)
def run_around_tests():
    # Clean tables before each test using the shared test_ingest engine
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield

def test_esg_api_lifecycle_and_tenant_isolation():
    # Setup Tenant A: signup, login, retrieve headers
    signup_a_res = client.post("/api/auth/signup", json={"email": "tenant_a@company.com", "password": "password_a"})
    assert signup_a_res.status_code == 201
    login_a_res = client.post("/api/auth/login", json={"email": "tenant_a@company.com", "password": "password_a"})
    assert login_a_res.status_code == 200
    token_a = login_a_res.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # Setup Tenant B: signup, login, retrieve headers
    signup_b_res = client.post("/api/auth/signup", json={"email": "tenant_b@company.com", "password": "password_b"})
    assert signup_b_res.status_code == 201
    login_b_res = client.post("/api/auth/login", json={"email": "tenant_b@company.com", "password": "password_b"})
    assert login_b_res.status_code == 200
    token_b = login_b_res.json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # Create Organizations in database
    db = TestingSessionLocal()
    
    user_a = db.query(User).filter(User.email == "tenant_a@company.com").first()
    user_b = db.query(User).filter(User.email == "tenant_b@company.com").first()

    org_a = Organization(id=uuid4(), name="Tenant A Corp")
    db.add(org_a)
    role_a = UserRole(user_id=user_a.id, organization_id=org_a.id, role="Admin")
    db.add(role_a)

    org_b = Organization(id=uuid4(), name="Tenant B Corp")
    db.add(org_b)
    role_b = UserRole(user_id=user_b.id, organization_id=org_b.id, role="Admin")
    db.add(role_b)

    db.commit()

    # Create Workspace and Project for Tenant A
    workspace_a = Workspace(id=uuid4(), organization_id=org_a.id, name="Corporate WS A")
    db.add(workspace_a)
    db.commit()
    project_a = Project(id=uuid4(), workspace_id=workspace_a.id, name="Project A1")
    db.add(project_a)
    db.commit()

    # Create Workspace and Project for Tenant B
    workspace_b = Workspace(id=uuid4(), organization_id=org_b.id, name="Corporate WS B")
    db.add(workspace_b)
    db.commit()
    project_b = Project(id=uuid4(), workspace_id=workspace_b.id, name="Project B1")
    db.add(project_b)
    db.commit()

    # Create Global ESG Framework
    framework = EsgFramework(id=uuid4(), framework_name="GRI", framework_version="2026", description="GRI Standards")
    db.add(framework)
    db.commit()

    # Save IDs locally before closing db
    org_a_id = org_a.id
    org_b_id = org_b.id
    workspace_a_id = workspace_a.id
    workspace_b_id = workspace_b.id
    project_a_id = project_a.id
    project_b_id = project_b.id
    framework_id = framework.id

    db.close()

    # ==========================================
    # 1. KPI CRUD
    # ==========================================
    kpi_payload = {
        "kpi_code": "ENV-CO2-S1",
        "name": "Scope 1 Emissions",
        "category": "Environmental",
        "unit": "tCO2e",
        "source_type": "automated_process",
        "calculation_method": {"target": 1000.0, "direction": "minimize"},
        "effective_from": "2026-01-01T00:00:00Z"
    }

    # POST /api/v1/esg/kpis (Tenant A)
    create_kpi_res = client.post(
        f"/api/v1/esg/kpis?tenant_id={org_a_id}", 
        json=kpi_payload, 
        headers=headers_a
    )
    assert create_kpi_res.status_code == 201
    kpi_data = create_kpi_res.json()["data"]
    assert kpi_data["kpi_code"] == "ENV-CO2-S1"
    assert kpi_data["version"] == 1
    kpi_id = kpi_data["id"]

    # GET /api/v1/esg/kpis (Tenant A - List)
    list_kpi_res = client.get(
        f"/api/v1/esg/kpis?tenant_id={org_a_id}&category=Environmental", 
        headers=headers_a
    )
    assert list_kpi_res.status_code == 200
    assert len(list_kpi_res.json()["data"]) == 1

    # GET /api/v1/esg/kpis/{id} (Tenant A - Details)
    get_kpi_res = client.get(f"/api/v1/esg/kpis/{kpi_id}", headers=headers_a)
    assert get_kpi_res.status_code == 200
    assert get_kpi_res.json()["data"]["name"] == "Scope 1 Emissions"

    # PUT /api/v1/esg/kpis/{id} (Tenant A - Update)
    update_payload = {"name": "Scope 1 Direct Emissions"}
    update_kpi_res = client.put(f"/api/v1/esg/kpis/{kpi_id}", json=update_payload, headers=headers_a)
    assert update_kpi_res.status_code == 200
    assert update_kpi_res.json()["data"]["name"] == "Scope 1 Direct Emissions"

    # POST /api/v1/esg/kpis (Tenant A - Version 2)
    kpi_v2_payload = kpi_payload.copy()
    kpi_v2_payload["version"] = 2
    kpi_v2_payload["name"] = "Scope 1 Emissions v2"
    kpi_v2_payload["parent_kpi_id"] = kpi_id
    create_kpi_v2_res = client.post(
        f"/api/v1/esg/kpis?tenant_id={org_a_id}", 
        json=kpi_v2_payload, 
        headers=headers_a
    )
    assert create_kpi_v2_res.status_code == 201
    kpi_v2_data = create_kpi_v2_res.json()["data"]
    assert kpi_v2_data["version"] == 2
    kpi_v2_id = kpi_v2_data["id"]

    # GET /api/v1/esg/kpis/{id}/versions (Tenant A)
    versions_res = client.get(f"/api/v1/esg/kpis/{kpi_id}/versions", headers=headers_a)
    assert versions_res.status_code == 200
    versions_data = versions_res.json()["data"]
    assert len(versions_data) == 2

    # ==========================================
    # 2. KPI VALUE APIs
    # ==========================================
    kpi_value_payload = {
        "kpi_definition_id": kpi_id,
        "workspace_id": str(workspace_a_id),
        "project_id": str(project_a_id),
        "period": "2026-Q1",
        "value": 1100.0,
        "is_manual": True
    }

    # POST /api/v1/esg/kpi-values (Tenant A)
    val_res = client.post("/api/v1/esg/kpi-values", json=kpi_value_payload, headers=headers_a)
    assert val_res.status_code == 201
    val_data = val_res.json()["data"]
    assert val_data["value"] == 1100.0
    val_id = val_data["id"]

    # GET /api/v1/esg/kpi-values (Tenant A - List)
    list_val_res = client.get(
        f"/api/v1/esg/kpi-values?workspace_id={workspace_a_id}&period=2026-Q1", 
        headers=headers_a
    )
    assert list_val_res.status_code == 200
    assert len(list_val_res.json()["data"]) == 1

    # ==========================================
    # 3. ESG SCORE APIs
    # ==========================================
    # Configure scoring profile
    prof_payload = {
        "name": "Standard ESG Profile",
        "environmental_weight": 0.50,
        "social_weight": 0.30,
        "governance_weight": 0.20,
        "kpi_weights": {"ENV-CO2-S1": 1.0}
    }
    client.post(f"/api/v1/esg/scoring-profiles?tenant_id={org_a_id}", json=prof_payload, headers=headers_a)

    # POST /api/v1/esg/calculate (Tenant A)
    calc_res = client.post(
        "/api/v1/esg/calculate", 
        json={"workspace_id": str(workspace_a_id), "period": "2026-Q1"}, 
        headers=headers_a
    )
    assert calc_res.status_code == 200
    score_data = calc_res.json()["data"]
    assert score_data["overall_score"] > 0.0
    score_id = score_data["id"]

    # GET /api/v1/esg/scores (Tenant A - List)
    scores_list_res = client.get(f"/api/v1/esg/scores?workspace_id={workspace_a_id}", headers=headers_a)
    assert scores_list_res.status_code == 200
    assert len(scores_list_res.json()["data"]) == 1

    # GET /api/v1/esg/scores/{id} (Tenant A)
    score_details_res = client.get(f"/api/v1/esg/scores/{score_id}", headers=headers_a)
    assert score_details_res.status_code == 200
    assert score_details_res.json()["data"]["overall_score"] == score_data["overall_score"]

    # ==========================================
    # 4. FRAMEWORK APIs
    # ==========================================
    # Seed a framework mapping
    db = TestingSessionLocal()
    mapping = FrameworkMapping(
        id=uuid4(),
        framework_id=framework_id,
        kpi_definition_id=UUID(kpi_id),
        framework_section="Section A",
        framework_principle="P1",
        framework_question="Q1",
        reporting_category="Mandatory",
        is_deleted=False
    )
    db.add(mapping)
    db.commit()
    db.close()

    # GET /api/v1/esg/frameworks
    fws_res = client.get("/api/v1/esg/frameworks", headers=headers_a)
    assert fws_res.status_code == 200
    assert len(fws_res.json()["data"]) == 1

    # GET /api/v1/esg/frameworks/{id}
    fw_details_res = client.get(f"/api/v1/esg/frameworks/{framework_id}", headers=headers_a)
    assert fw_details_res.status_code == 200
    assert fw_details_res.json()["data"]["framework_name"] == "GRI"

    # GET /api/v1/esg/frameworks/{id}/mappings (Tenant A)
    mappings_res = client.get(
        f"/api/v1/esg/frameworks/{framework_id}/mappings?tenant_id={org_a_id}", 
        headers=headers_a
    )
    assert mappings_res.status_code == 200
    assert len(mappings_res.json()["data"]) == 1

    # ==========================================
    # 5. EVIDENCE APIs
    # ==========================================
    # Seed evidence in db
    db = TestingSessionLocal()
    evidence = EsgEvidence(
        id=uuid4(),
        kpi_value_id=UUID(val_id),
        tenant_id=org_a_id,
        source_description="Test Description",
        source_entity_type="carbon_attribution",
        source_entity_id=uuid4(),
        calculation_steps={"sum": 1100.0},
        lineage_path={"steps": ["dataset", "attribution"]},
        is_deleted=False
    )
    db.add(evidence)
    db.commit()
    evidence_id = evidence.id
    db.close()

    # GET /api/v1/esg/evidence (Tenant A)
    ev_list_res = client.get(f"/api/v1/esg/evidence?kpi_value_id={val_id}", headers=headers_a)
    assert ev_list_res.status_code == 200
    assert len(ev_list_res.json()["data"]) == 1
    assert ev_list_res.json()["data"][0]["id"] == str(evidence_id)

    # GET /api/v1/esg/evidence/{id} (Tenant A)
    ev_details_res = client.get(f"/api/v1/esg/evidence/{evidence_id}", headers=headers_a)
    assert ev_details_res.status_code == 200
    assert ev_details_res.json()["data"]["source_description"] == "Test Description"

    # GET /api/v1/esg/evidence/{id}/lineage (Tenant A)
    ev_lin_res = client.get(f"/api/v1/esg/evidence/{evidence_id}/lineage", headers=headers_a)
    assert ev_lin_res.status_code == 200
    assert "lineage_path" in ev_lin_res.json()["data"]

    # GET /api/v1/esg/evidence/kpi-value/{kpi_value_id}/lineage (Tenant A)
    ev_kpi_lin_res = client.get(f"/api/v1/esg/evidence/kpi-value/{val_id}/lineage", headers=headers_a)
    assert ev_kpi_lin_res.status_code == 200
    assert "lineage_path" in ev_kpi_lin_res.json()["data"]

    # ==========================================
    # 6. TENANT ISOLATION & ANTI-ENUMERATION
    # ==========================================
    # Tenant B tries to retrieve Tenant A's KPI -> 404 Not Found
    get_kpi_b_res = client.get(f"/api/v1/esg/kpis/{kpi_id}", headers=headers_b)
    assert get_kpi_b_res.status_code == 404

    # Tenant B tries to retrieve Tenant A's KPI versions -> 404 Not Found
    get_kpi_b_versions_res = client.get(f"/api/v1/esg/kpis/{kpi_id}/versions", headers=headers_b)
    assert get_kpi_b_versions_res.status_code == 404

    # Tenant B tries to update Tenant A's KPI -> 404 Not Found
    update_kpi_b_res = client.put(f"/api/v1/esg/kpis/{kpi_id}", json=update_payload, headers=headers_b)
    assert update_kpi_b_res.status_code == 404

    # Tenant B tries to retrieve Tenant A's ESG Score details -> 404 Not Found
    get_score_b_res = client.get(f"/api/v1/esg/scores/{score_id}", headers=headers_b)
    assert get_score_b_res.status_code == 404

    # Tenant B tries to retrieve Tenant A's Evidence details -> 404 Not Found
    get_ev_b_res = client.get(f"/api/v1/esg/evidence/{evidence_id}", headers=headers_b)
    assert get_ev_b_res.status_code == 404

    # Tenant B tries to retrieve Tenant A's Evidence lineage -> 404 Not Found
    get_ev_b_lin_res = client.get(f"/api/v1/esg/evidence/{evidence_id}/lineage", headers=headers_b)
    assert get_ev_b_lin_res.status_code == 404

    # Tenant B retrieves Framework Mappings (Tenant B has no KPIs, should return empty list of mappings)
    mappings_b_res = client.get(
        f"/api/v1/esg/frameworks/{framework_id}/mappings?tenant_id={org_b_id}", 
        headers=headers_b
    )
    assert mappings_b_res.status_code == 200
    assert len(mappings_b_res.json()["data"]) == 0

    # ==========================================
    # 7. AUDIT LOGGING VERIFICATION
    # ==========================================
    db = TestingSessionLocal()
    logs = db.query(AuditLog).filter(AuditLog.tenant_id == org_a_id).all()
    actions = [log.action for log in logs]
    
    # Assert crucial audit actions occurred
    assert "kpi_created" in actions or "Created KPI definition" in [l.details for l in logs]
    assert "kpi_updated" in actions
    assert "kpi_value_recorded" in actions
    assert "esg_score_calculated" in [l.action for l in db.query(AuditLog).all()]
    assert "Evidence accessed" in actions
    assert "Framework mapping viewed" in actions
    
    db.close()
