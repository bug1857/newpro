import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.core.database import Base, get_db

# Create test sqlite database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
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
    # Clean tables before each test
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield

def test_signup_and_login():
    # Test Signup
    res = client.post("/api/auth/signup", json={"email": "test@company.com", "password": "securepassword"})
    assert res.status_code == 201
    data = res.json()
    assert data["email"] == "test@company.com"
    assert "id" in data

    # Test Login
    res = client.post("/api/auth/login", json={"email": "test@company.com", "password": "securepassword"})
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

def test_organizations_and_workspaces():
    # Signup & Login
    client.post("/api/auth/signup", json={"email": "admin@company.com", "password": "adminpassword"})
    login_res = client.post("/api/auth/login", json={"email": "admin@company.com", "password": "adminpassword"})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create Org
    org_res = client.post("/api/organizations/", json={"name": "SustainOrg"}, headers=headers)
    assert org_res.status_code == 201
    org_data = org_res.json()
    org_id = org_data["id"]

    # Create Workspace
    ws_res = client.post("/api/workspaces/", json={"organization_id": org_id, "name": "WorkSpace1"}, headers=headers)
    assert ws_res.status_code == 201
    ws_data = ws_res.json()
    assert ws_data["name"] == "WorkSpace1"
