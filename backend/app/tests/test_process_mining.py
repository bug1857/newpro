import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from uuid import UUID

from app.main import app
from app.core.database import Base, get_db
from app.models.models import (
    User, 
    Organization, 
    Workspace, 
    Project, 
    Dataset, 
    ProcessAnalysis, 
    ProcessModel, 
    ProcessVariant, 
    ProcessBottleneck, 
    ProcessGraph
)
from app.services.process_discovery_service import ProcessDiscoveryService
from app.tests.test_ingestion import TestingSessionLocal, client, create_user_and_workspace

def test_process_discovery_lifecycle():
    # Setup context
    headers, org_id, ws_id = create_user_and_workspace()
    db = TestingSessionLocal()
    
    # Fetch user details
    user = db.query(User).filter(User.email == "member@company.com").first()
    assert user is not None
    
    # Create Project
    proj_res = client.post(
        "/api/projects/",
        json={"workspace_id": ws_id, "name": "Manufacturing Audit"},
        headers=headers
    )
    assert proj_res.status_code == 201
    proj_id = proj_res.json()["id"]

    # Create Mock CSV file with chronological process steps
    mock_csv_content = (
        "event_id,case_id,activity,timestamp,co2e,object_id,object_type\n"
        "e1,c1,Order Received,2026-06-16T12:00:00Z,10.0,obj_1,Order\n"
        "e2,c1,Manufacturing,2026-06-16T13:00:00Z,150.0,obj_1,Order\n"
        "e3,c1,Shipping,2026-06-16T14:30:00Z,50.0,obj_1,Order\n"
        "e4,c2,Order Received,2026-06-16T12:05:00Z,10.0,obj_2,Order\n"
        "e5,c2,Shipping,2026-06-16T13:30:00Z,50.0,obj_2,Order\n"
    )
    with open("test_process.csv", "w") as f:
        f.write(mock_csv_content)

    # Upload Dataset
    with open("test_process.csv", "rb") as f:
        upload_res = client.post(
            "/api/ingestion/upload",
            data={"workspace_id": ws_id},
            files={"file": ("test_process.csv", f, "text/csv")},
            headers=headers
        )
    assert upload_res.status_code == 201
    dataset_id = upload_res.json()["id"]

    # Clean up mock file
    if os.path.exists("test_process.csv"):
        os.remove("test_process.csv")

    # Map Dataset Columns
    mappings = {
        "event_id": "event_id",
        "case_id": "case_id",
        "activity": "activity",
        "timestamp": "timestamp",
        "co2e": "carbon_emissions",
        "object_id": "object_id",
        "object_type": "object_type"
    }
    map_res = client.put(
        f"/api/ingestion/datasets/{dataset_id}/map",
        json={"mappings": mappings},
        headers=headers
    )
    assert map_res.status_code == 200

    # Run Process Discovery Service directly using DB Session
    discovery_service = ProcessDiscoveryService(db)
    analysis = discovery_service.trigger_discovery(
        workspace_id=UUID(ws_id),
        project_id=UUID(proj_id),
        dataset_id=UUID(dataset_id),
        tenant_id=UUID(org_id),
        user_id=user.id
    )

    assert analysis is not None
    assert analysis.status == "completed"
    assert analysis.analysis_version == 1
    assert analysis.completed_at is not None

    # Verify Process Model details
    model = db.query(ProcessModel).filter(ProcessModel.analysis_id == analysis.id).first()
    assert model is not None
    assert model.activity_count == 3
    assert model.edge_count > 0
    assert model.object_type_count == 1
    
    # Verify summary metrics
    metrics = model.metadata_fields["summary_metrics"]
    assert metrics["total_events"] == 5
    assert metrics["total_cases"] == 2
    assert metrics["total_activities"] == 3
    assert metrics["average_case_length"] == 2.5
    assert metrics["average_throughput_time"] == 7050.0

    # Verify Process Variants
    variants = db.query(ProcessVariant).filter(ProcessVariant.analysis_id == analysis.id).all()
    assert len(variants) == 2  
    
    # Verify Bottlenecks
    bottlenecks = db.query(ProcessBottleneck).filter(ProcessBottleneck.analysis_id == analysis.id).all()
    assert len(bottlenecks) > 0

    # Verify Graph persistence
    graph = db.query(ProcessGraph).filter(ProcessGraph.analysis_id == analysis.id).first()
    assert graph is not None
    assert len(graph.graph_data["nodes"]) == 3
    assert len(graph.graph_data["edges"]) > 0

    db.close()

def test_process_api_endpoints():
    # Setup context
    headers, org_id, ws_id = create_user_and_workspace()
    db = TestingSessionLocal()
    
    # Create Project
    proj_res = client.post(
        "/api/projects/",
        json={"workspace_id": ws_id, "name": "API Audit Project"},
        headers=headers
    )
    assert proj_res.status_code == 201
    proj_id = proj_res.json()["id"]

    # Create Mock CSV file with chronological process steps
    mock_csv_content = (
        "event_id,case_id,activity,timestamp,co2e,object_id,object_type\n"
        "e1,c1,Order Received,2026-06-16T12:00:00Z,10.0,obj_1,Order\n"
        "e2,c1,Manufacturing,2026-06-16T13:00:00Z,150.0,obj_1,Order\n"
        "e3,c1,Shipping,2026-06-16T14:30:00Z,50.0,obj_1,Order\n"
        "e4,c2,Order Received,2026-06-16T12:05:00Z,10.0,obj_2,Order\n"
        "e5,c2,Shipping,2026-06-16T13:30:00Z,50.0,obj_2,Order\n"
    )
    with open("test_api_process.csv", "w") as f:
        f.write(mock_csv_content)

    # Upload Dataset
    with open("test_api_process.csv", "rb") as f:
        upload_res = client.post(
            "/api/ingestion/upload",
            data={"workspace_id": ws_id},
            files={"file": ("test_api_process.csv", f, "text/csv")},
            headers=headers
        )
    assert upload_res.status_code == 201
    dataset_id = upload_res.json()["id"]

    # Clean up mock file
    if os.path.exists("test_api_process.csv"):
        os.remove("test_api_process.csv")

    # Map Dataset Columns
    mappings = {
        "event_id": "event_id",
        "case_id": "case_id",
        "activity": "activity",
        "timestamp": "timestamp",
        "co2e": "carbon_emissions",
        "object_id": "object_id",
        "object_type": "object_type"
    }
    map_res = client.put(
        f"/api/ingestion/datasets/{dataset_id}/map",
        json={"mappings": mappings},
        headers=headers
    )
    assert map_res.status_code == 200

    # Test POST /api/process/discover
    disc_res = client.post(
        "/api/process/discover",
        json={
            "workspace_id": ws_id,
            "project_id": proj_id,
            "dataset_id": dataset_id
        },
        headers=headers
    )
    assert disc_res.status_code == 202
    analysis_id = disc_res.json()["id"]

    # Test GET /api/process/history
    hist_res = client.get(
        f"/api/process/history?workspace_id={ws_id}&project_id={proj_id}",
        headers=headers
    )
    assert hist_res.status_code == 200
    assert len(hist_res.json()) >= 1
    assert hist_res.json()[0]["id"] == analysis_id

    # Test GET /api/process/{id}
    sum_res = client.get(
        f"/api/process/{analysis_id}",
        headers=headers
    )
    assert sum_res.status_code == 200
    res_data = sum_res.json()
    assert res_data["status"] == "completed"
    assert "object_centric_summary" in res_data["summary_metrics"]
    obj_sum = res_data["summary_metrics"]["object_centric_summary"]
    assert obj_sum["total_objects"] == 2
    assert "Order" in obj_sum["object_types"]

    # Test GET /api/process/{id}/variants
    var_res = client.get(
        f"/api/process/{analysis_id}/variants",
        headers=headers
    )
    assert var_res.status_code == 200
    assert len(var_res.json()) == 2

    # Test GET /api/process/{id}/bottlenecks
    bot_res = client.get(
        f"/api/process/{analysis_id}/bottlenecks",
        headers=headers
    )
    assert bot_res.status_code == 200
    assert len(bot_res.json()) > 0

    # Test GET /api/process/{id}/graph
    graph_res = client.get(
        f"/api/process/{analysis_id}/graph",
        headers=headers
    )
    assert graph_res.status_code == 200
    graph_data = graph_res.json()
    assert "nodes" in graph_data
    assert "edges" in graph_data
    assert "frequencies" in graph_data
    assert "metadata" in graph_data
    assert len(graph_data["nodes"]) == 3
    assert graph_data["metadata"]["node_count"] == 3

    # Test isolation / access boundaries
    # Try fetching with empty/no header
    unauth_res = client.get(f"/api/process/{analysis_id}")
    assert unauth_res.status_code == 401

    db.close()

def test_carbon_attribution_lifecycle():
    # Setup context
    headers, org_id, ws_id = create_user_and_workspace()
    db = TestingSessionLocal()
    
    # Create Project
    proj_res = client.post(
        "/api/projects/",
        json={"workspace_id": ws_id, "name": "Carbon Audit"},
        headers=headers
    )
    proj_id = proj_res.json()["id"]

    # Seed Emission Factors for the three activities
    from app.models.models import EmissionFactor, ReferenceModel
    from datetime import datetime
    import uuid

    activities = ["Order Received", "Manufacturing", "Shipping"]
    for act in activities:
        ef = EmissionFactor(
            id=uuid.uuid4(),
            tenant_id=UUID(org_id),
            activity_name=act,
            factor_value=2.5 if act == "Manufacturing" else 0.5,
            unit="kg CO2e",
            source_name="ecoinvent",
            source_version="3.9",
            effective_date=datetime.utcnow(),
            created_at=datetime.utcnow()
        )
        db.add(ef)
    db.commit()

    # Create Reference Model (required for conformance check)
    ref_model = ReferenceModel(
        id=uuid.uuid4(),
        tenant_id=UUID(org_id),
        workspace_id=UUID(ws_id),
        project_id=UUID(proj_id),
        model_name="Standard Process Model",
        version=1,
        status="active",
        model_definition={
            "format": "pnml",
            "content": (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<pnml>\n'
                '  <net id="net1" type="http://www.pnml.org/version-2009/grammar/pnmlcoremodel">\n'
                '    <page id="page0">\n'
                '      <place id="p_start"/>\n'
                '      <place id="p1"/>\n'
                '      <place id="p2"/>\n'
                '      <place id="p_end"/>\n'
                '      <transition id="t_order"><name><text>Order Received</text></name></transition>\n'
                '      <transition id="t_mfg"><name><text>Manufacturing</text></name></transition>\n'
                '      <transition id="t_ship"><name><text>Shipping</text></name></transition>\n'
                '      <arc id="a1" source="p_start" target="t_order"/>\n'
                '      <arc id="a2" source="t_order" target="p1"/>\n'
                '      <arc id="a3" source="p1" target="t_mfg"/>\n'
                '      <arc id="a4" source="t_mfg" target="p2"/>\n'
                '      <arc id="a5" source="p2" target="t_ship"/>\n'
                '      <arc id="a6" source="t_ship" target="p_end"/>\n'
                '    </page>\n'
                '    <finalmarkings/>\n'
                '  </net>\n'
                '</pnml>'
            ),
            "carbon_budget": 500.0
        }
    )
    db.add(ref_model)
    db.commit()

    # Create CSV and Ingest
    mock_csv_content = (
        "event_id,case_id,activity,timestamp,co2e,object_id,object_type\n"
        "e1,c1,Order Received,2026-06-16T12:00:00Z,10.0,obj_1,Order\n"
        "e2,c1,Manufacturing,2026-06-16T13:00:00Z,150.0,obj_1,Order\n"
        "e3,c1,Shipping,2026-06-16T14:30:00Z,50.0,obj_1,Order\n"
        "e4,c2,Order Received,2026-06-16T12:05:00Z,10.0,obj_2,Order\n"
        "e5,c2,Shipping,2026-06-16T13:30:00Z,50.0,obj_2,Order\n"
    )
    with open("test_carbon.csv", "w") as f:
        f.write(mock_csv_content)

    with open("test_carbon.csv", "rb") as f:
        upload_res = client.post(
            "/api/ingestion/upload",
            data={"workspace_id": ws_id},
            files={"file": ("test_carbon.csv", f, "text/csv")},
            headers=headers
        )
    dataset_id = upload_res.json()["id"]
    import os
    if os.path.exists("test_carbon.csv"):
        os.remove("test_carbon.csv")

    # Map Dataset
    mappings = {
        "event_id": "event_id",
        "case_id": "case_id",
        "activity": "activity",
        "timestamp": "timestamp",
        "co2e": "carbon_emissions",
        "object_id": "object_id",
        "object_type": "object_type"
    }
    client.put(
        f"/api/ingestion/datasets/{dataset_id}/map",
        json={"mappings": mappings},
        headers=headers
    )

    # Discover Process
    disc_res = client.post(
        "/api/process/discover",
        json={
            "workspace_id": ws_id,
            "project_id": proj_id,
            "dataset_id": dataset_id
        },
        headers=headers
    )
    analysis_id = disc_res.json()["id"]

    # Conformance check
    conf_res = client.post(
        f"/api/process/{analysis_id}/conformance",
        json={"reference_model_id": str(ref_model.id)},
        headers=headers
    )
    assert conf_res.status_code == 201
    assert conf_res.json()["success"] is True

    # Run Carbon Attribution
    carb_res = client.get(
        f"/api/process/{analysis_id}/carbon-attribution",
        headers=headers
    )
    assert carb_res.status_code == 200
    res_data = carb_res.json()
    assert res_data["success"] is True
    assert "activity_emissions" in res_data["data"]
    assert "variant_emissions" in res_data["data"]

    # Verify updated conformance metrics
    conf_query = client.get(f"/api/process/{analysis_id}/conformance", headers=headers)
    assert conf_query.status_code == 200
    conf_data = conf_query.json()
    assert conf_data["success"] is True
    assert conf_data["data"]["actual_emissions"] == res_data["data"]["actual_emissions"]
    assert conf_data["data"]["carbon_fitness_score"] > 0.0

    db.close()


def test_sprint4_apis():
    # Setup context
    headers, org_id, ws_id = create_user_and_workspace()
    db = TestingSessionLocal()

    # Create Project
    proj_res = client.post(
        "/api/projects/",
        json={"workspace_id": ws_id, "name": "Sprint 4 Project"},
        headers=headers
    )
    proj_id = proj_res.json()["id"]

    # 1. Reference Model APIs
    # POST
    model_def = {
        "format": "pnml",
        "content": "<pnml></pnml>",
        "carbon_budget": 1000.0
    }
    ref_res = client.post(
        "/api/conformance/reference-models",
        json={
            "workspace_id": ws_id,
            "project_id": proj_id,
            "model_name": "Normative Process Model v1",
            "model_definition": model_def
        },
        headers=headers
    )
    assert ref_res.status_code == 201
    model_data = ref_res.json()
    assert model_data["success"] is True
    model_id = model_data["data"]["id"]
    assert model_data["data"]["version"] == 1

    # POST (Version 2 with parent)
    ref_res_v2 = client.post(
        "/api/conformance/reference-models",
        json={
            "workspace_id": ws_id,
            "project_id": proj_id,
            "model_name": "Normative Process Model v2",
            "model_definition": model_def,
            "parent_model_id": model_id
        },
        headers=headers
    )
    assert ref_res_v2.status_code == 201
    model_data_v2 = ref_res_v2.json()
    assert model_data_v2["data"]["version"] == 2

    # GET List (with pagination and sorting)
    list_res = client.get(
        f"/api/conformance/reference-models?workspace_id={ws_id}&project_id={proj_id}&limit=5&offset=0&sort_by=version&sort_order=desc",
        headers=headers
    )
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert list_data["success"] is True
    assert len(list_data["data"]) == 2
    assert list_data["data"][0]["version"] == 2
    assert list_data["metadata"]["total"] == 2

    # GET Single
    get_res = client.get(
        f"/api/conformance/reference-models/{model_id}",
        headers=headers
    )
    assert get_res.status_code == 200
    assert get_res.json()["success"] is True
    assert get_res.json()["data"]["model_name"] == "Normative Process Model v1"

    # PUT
    put_res = client.put(
        f"/api/conformance/reference-models/{model_id}",
        json={"model_name": "Updated Model Name"},
        headers=headers
    )
    assert put_res.status_code == 200
    assert put_res.json()["data"]["model_name"] == "Updated Model Name"

    # Seed Emission Factors
    from app.models.models import EmissionFactor
    from datetime import datetime
    import uuid

    ef = EmissionFactor(
        id=uuid.uuid4(),
        tenant_id=UUID(org_id),
        activity_name="Order Received",
        factor_value=1.5,
        unit="kg CO2e",
        source_name="ecoinvent",
        source_version="3.9",
        effective_date=datetime.utcnow(),
        created_at=datetime.utcnow()
    )
    db.add(ef)
    db.commit()

    # Create CSV and Ingest
    mock_csv_content = (
        "event_id,case_id,activity,timestamp,co2e,object_id,object_type\n"
        "e1,c1,Order Received,2026-06-16T12:00:00Z,10.0,obj_1,Order\n"
    )
    with open("test_sprint4.csv", "w") as f:
        f.write(mock_csv_content)

    with open("test_sprint4.csv", "rb") as f:
        upload_res = client.post(
            "/api/ingestion/upload",
            data={"workspace_id": ws_id},
            files={"file": ("test_sprint4.csv", f, "text/csv")},
            headers=headers
        )
    dataset_id = upload_res.json()["id"]
    import os
    if os.path.exists("test_sprint4.csv"):
        os.remove("test_sprint4.csv")

    # Map Dataset
    mappings = {
        "event_id": "event_id",
        "case_id": "case_id",
        "activity": "activity",
        "timestamp": "timestamp",
        "co2e": "carbon_emissions",
        "object_id": "object_id",
        "object_type": "object_type"
    }
    client.put(
        f"/api/ingestion/datasets/{dataset_id}/map",
        json={"mappings": mappings},
        headers=headers
    )

    # Discover Process
    disc_res = client.post(
        "/api/process/discover",
        json={
            "workspace_id": ws_id,
            "project_id": proj_id,
            "dataset_id": dataset_id
        },
        headers=headers
    )
    analysis_id = disc_res.json()["id"]

    # Conformance check
    pnml_content = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<pnml>\n'
        '  <net id="net1" type="http://www.pnml.org/version-2009/grammar/pnmlcoremodel">\n'
        '    <page id="page0">\n'
        '      <place id="p_start"/>\n'
        '      <place id="p_end"/>\n'
        '      <transition id="t_order"><name><text>Order Received</text></name></transition>\n'
        '      <arc id="a1" source="p_start" target="t_order"/>\n'
        '      <arc id="a2" source="t_order" target="p_end"/>\n'
        '    </page>\n'
        '    <finalmarkings/>\n'
        '  </net>\n'
        '</pnml>'
    )
    client.put(
        f"/api/conformance/reference-models/{model_id}",
        json={"model_definition": {"format": "pnml", "content": pnml_content, "carbon_budget": 50.0}},
        headers=headers
    )

    # Trigger Conformance
    conf_trigger_res = client.post(
        f"/api/process/{analysis_id}/conformance",
        json={"reference_model_id": str(model_id)},
        headers=headers
    )
    assert conf_trigger_res.status_code == 201
    assert conf_trigger_res.json()["success"] is True

    # 2. Conformance APIs
    # GET Conformance result
    conf_get_res = client.get(
        f"/api/process/{analysis_id}/conformance",
        headers=headers
    )
    assert conf_get_res.status_code == 200
    assert conf_get_res.json()["success"] is True

    # GET Deviations (paginated, sorted, filtered)
    dev_res = client.get(
        f"/api/process/{analysis_id}/deviations?limit=10&offset=0&sort_by=created_at&sort_order=desc",
        headers=headers
    )
    assert dev_res.status_code == 200
    assert dev_res.json()["success"] is True

    # 3. Carbon Attribution APIs
    # GET Carbon Attribution
    carb_get_res = client.get(
        f"/api/process/{analysis_id}/carbon-attribution",
        headers=headers
    )
    assert carb_get_res.status_code == 200
    assert carb_get_res.json()["success"] is True

    # GET Hotspots (paginated, sorted, filtered)
    hot_res = client.get(
        f"/api/process/{analysis_id}/hotspots?limit=5&offset=0&sort_by=emissions&sort_order=desc",
        headers=headers
    )
    assert hot_res.status_code == 200
    assert hot_res.json()["success"] is True

    # GET Carbon Fitness
    fit_res = client.get(
        f"/api/process/{analysis_id}/carbon-fitness",
        headers=headers
    )
    assert fit_res.status_code == 200
    assert fit_res.json()["success"] is True
    assert fit_res.json()["data"]["carbon_fitness_score"] >= 0.0

    # 4. DELETE Reference Model
    del_res = client.delete(
        f"/api/conformance/reference-models/{model_id}",
        headers=headers
    )
    assert del_res.status_code == 200
    assert del_res.json()["success"] is True

    db.close()


def test_sprint4_tenant_isolation_probing():
    # Setup Tenant A
    client.post("/api/auth/signup", json={"email": "tenantA@company.com", "password": "tenantApassword"})
    login_res_a = client.post("/api/auth/login", json={"email": "tenantA@company.com", "password": "tenantApassword"})
    token_a = login_res_a.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}
    
    org_res_a = client.post("/api/organizations/", json={"name": "Org A"}, headers=headers_a)
    org_id_a = org_res_a.json()["id"]
    ws_res_a = client.post("/api/workspaces/", json={"organization_id": org_id_a, "name": "Workspace A"}, headers=headers_a)
    ws_id_a = ws_res_a.json()["id"]
    proj_res_a = client.post("/api/projects/", json={"workspace_id": ws_id_a, "name": "Project A"}, headers=headers_a)
    proj_id_a = proj_res_a.json()["id"]

    # Setup Tenant B
    client.post("/api/auth/signup", json={"email": "tenantB@company.com", "password": "tenantBpassword"})
    login_res_b = client.post("/api/auth/login", json={"email": "tenantB@company.com", "password": "tenantBpassword"})
    token_b = login_res_b.json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}
    
    org_res_b = client.post("/api/organizations/", json={"name": "Org B"}, headers=headers_b)
    org_id_b = org_res_b.json()["id"]
    ws_res_b = client.post("/api/workspaces/", json={"organization_id": org_id_b, "name": "Workspace B"}, headers=headers_b)
    ws_id_b = ws_res_b.json()["id"]
    proj_res_b = client.post("/api/projects/", json={"workspace_id": ws_id_b, "name": "Project B"}, headers=headers_b)
    proj_id_b = proj_res_b.json()["id"]

    # Seed Reference Model under Tenant B
    model_def = {"format": "pnml", "content": "<pnml></pnml>", "carbon_budget": 1000.0}
    ref_res_b = client.post(
        "/api/conformance/reference-models",
        json={
            "workspace_id": ws_id_b,
            "project_id": proj_id_b,
            "model_name": "Tenant B Model",
            "model_definition": model_def
        },
        headers=headers_b
    )
    assert ref_res_b.status_code == 201
    model_id_b = ref_res_b.json()["data"]["id"]

    # Tenant A attempts to access Tenant B's model by UUID
    probing_res = client.get(
        f"/api/conformance/reference-models/{model_id_b}",
        headers=headers_a
    )
    # MUST return 404 instead of 403 or success
    assert probing_res.status_code == 404

    # Seed Process Analysis under Tenant B
    db = TestingSessionLocal()
    from app.models.models import ProcessAnalysis, Dataset
    import uuid
    from datetime import datetime

    ds_b = Dataset(
        id=uuid.uuid4(),
        workspace_id=uuid.UUID(ws_id_b),
        name="test.csv",
        original_file_path="storage/test.csv",
        file_size=100,
        status="ready",
        created_at=datetime.utcnow()
    )
    db.add(ds_b)
    db.commit()

    analysis_b = ProcessAnalysis(
        id=uuid.uuid4(),
        tenant_id=uuid.UUID(org_id_b),
        workspace_id=uuid.UUID(ws_id_b),
        project_id=uuid.UUID(proj_id_b),
        dataset_id=ds_b.id,
        status="completed",
        created_at=datetime.utcnow()
    )
    db.add(analysis_b)
    db.commit()
    analysis_id_b = analysis_b.id
    db.close()

    # Tenant A attempts to access Tenant B's analysis run
    probing_analysis_res = client.get(
        f"/api/process/{analysis_id_b}/conformance",
        headers=headers_a
    )
    assert probing_analysis_res.status_code == 404


