import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from uuid import uuid4
from app.main import app
from app.core.database import Base, get_db
from app.models.models import User, Organization, Workspace, UserRole

SQLALCHEMY_DATABASE_URL = "sqlite:///./test_ingest.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

@pytest.fixture(autouse=True)
def run_around_tests():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    # Cleanup any saved files in storage directory
    if os.path.exists("storage"):
        for f in os.listdir("storage"):
            if f.endswith(".csv") and f != "c4ff4826-e7ae-437a-8ed8-0d3877806d5d_orig.csv":
                os.remove(os.path.join("storage", f))

def create_user_and_workspace():
    # Create User
    client.post("/api/auth/signup", json={"email": "member@company.com", "password": "memberpassword"})
    login_res = client.post("/api/auth/login", json={"email": "member@company.com", "password": "memberpassword"})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # Create Org & Workspace
    org_res = client.post("/api/organizations/", json={"name": "SustainOrg"}, headers=headers)
    org_id = org_res.json()["id"]
    ws_res = client.post("/api/workspaces/", json={"organization_id": org_id, "name": "WorkSpace1"}, headers=headers)
    ws_id = ws_res.json()["id"]
    
    return headers, org_id, ws_id

def test_csv_upload_validation_and_preview():
    headers, org_id, ws_id = create_user_and_workspace()
    
    # Create a mock CSV file
    mock_csv_content = "event_id,case_id,activity,timestamp,co2e\ne1,c1,Shipment,2026-06-16T12:00:00Z,45.2\ne2,c1,Deliver,2026-06-16T13:00:00Z,12.5\n"
    with open("test_upload.csv", "w") as f:
        f.write(mock_csv_content)
        
    # Test file format validation (send non-csv)
    with open("test_upload.csv", "rb") as f:
        res = client.post(
            "/api/ingestion/upload",
            data={"workspace_id": ws_id},
            files={"file": ("test.txt", f, "text/plain")},
            headers=headers
        )
    assert res.status_code == 400
    assert "Only CSV file format is supported" in res.json()["detail"]

    # Test valid CSV upload
    with open("test_upload.csv", "rb") as f:
        res = client.post(
            "/api/ingestion/upload",
            data={"workspace_id": ws_id},
            files={"file": ("test_upload.csv", f, "text/csv")},
            headers=headers
        )
    assert res.status_code == 201
    data = res.json()
    dataset_id = data["id"]
    assert data["name"] == "test_upload.csv"
    assert data["dataset_type"] == "csv"
    assert data["version"] == 1
    assert data["is_archived"] is False
    assert data["is_deleted"] is False
    assert "event_id" in data["headers"]

    # Clean up local file helper
    if os.path.exists("test_upload.csv"):
        os.remove("test_upload.csv")

    # Test preview API
    preview_res = client.get(f"/api/ingestion/datasets/{dataset_id}/preview", headers=headers)
    assert preview_res.status_code == 200
    preview_data = preview_res.json()
    assert len(preview_data["preview"]) == 2
    assert preview_data["preview"][0][0] == "e1"

    # Test list API
    list_res = client.get(f"/api/ingestion/datasets?workspace_id={ws_id}", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    # Test Mapping API
    mappings = {"event_id": "EventId", "timestamp": "Timestamp"}
    map_res = client.put(f"/api/ingestion/datasets/{dataset_id}/map", json={"mappings": mappings}, headers=headers)
    assert map_res.status_code == 200
    assert map_res.json()["status"] == "ready"

    # Test Archive API
    arch_res = client.post(f"/api/ingestion/datasets/{dataset_id}/archive", headers=headers)
    assert arch_res.status_code == 200
    assert arch_res.json()["is_archived"] is True

    # Test Restore API
    rest_res = client.post(f"/api/ingestion/datasets/{dataset_id}/restore", headers=headers)
    assert rest_res.status_code == 200
    assert rest_res.json()["is_archived"] is False

    # Test Soft Delete API
    del_res = client.delete(f"/api/ingestion/datasets/{dataset_id}", headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["is_deleted"] is True

    # After soft delete, listing should exclude it
    list_res2 = client.get(f"/api/ingestion/datasets?workspace_id={ws_id}", headers=headers)
    assert len(list_res2.json()) == 0
