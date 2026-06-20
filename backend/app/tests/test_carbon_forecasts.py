import pytest
from uuid import uuid4, UUID
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

from app.main import app
from app.core.database import Base
from app.models.models import (
    User, Organization, Workspace, Project, UserRole, ProcessAnalysis,
    ConformanceResult, CarbonForecast, ForecastMethod, AuditLog, Dataset
)
from app.tests.test_ingestion import TestingSessionLocal, client, engine
from app.services.carbon_forecast_service import CarbonForecastService

@pytest.fixture(autouse=True)
def run_around_tests():
    # Clean tables before each test using the shared test engine
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield

def setup_tenant_and_project(db, email="tenant@company.com", org_name="Tenant Corp"):
    signup_res = client.post("/api/auth/signup", json={"email": email, "password": "password"})
    assert signup_res.status_code == 201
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

    return org.id, workspace.id, project.id, analysis.id, user.id, headers, dataset.id

def setup_history(db, tenant_id, workspace_id, project_id, dataset_id, values=[100.0, 150.0, 200.0]):
    base_time = datetime.utcnow() - timedelta(days=10)
    for i, val in enumerate(values):
        analysis = ProcessAnalysis(
            id=uuid4(),
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            project_id=project_id,
            dataset_id=dataset_id,
            status="completed",
            created_at=base_time + timedelta(days=i)
        )
        db.add(analysis)
        db.commit()
        
        conf = ConformanceResult(
            id=uuid4(),
            analysis_id=analysis.id,
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            project_id=project_id,
            fitness_score=0.9,
            precision_score=0.9,
            carbon_fitness_score=0.9,
            carbon_budget=1000.0,
            actual_emissions=val,
            excess_emissions=0.0,
            budget_exceeded=False
        )
        db.add(conf)
        db.commit()

def test_linear_trend_forecast():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers, dataset_id = setup_tenant_and_project(db)
    
    # 3 points: 100, 150, 200
    # Linear trend: average change = (200 - 100) / 2 = 50
    # Next predicted = 200 + 50 = 250
    setup_history(db, tenant_id, workspace_id, project_id, dataset_id, [100.0, 150.0, 200.0])
    
    service = CarbonForecastService(db)
    forecast = service.generate_forecast(
        tenant_id=tenant_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=analysis_id,
        forecast_period="2027",
        forecast_method=ForecastMethod.LINEAR_TREND,
        user_id=user_id
    )
    
    assert forecast.predicted_emissions == 250.0
    assert forecast.forecast_method == ForecastMethod.LINEAR_TREND
    db.close()

def test_moving_average_forecast():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers, dataset_id = setup_tenant_and_project(db)
    
    # 3 points: 100, 150, 200
    # Moving average (N=3) = (100 + 150 + 200) / 3 = 150.0
    setup_history(db, tenant_id, workspace_id, project_id, dataset_id, [100.0, 150.0, 200.0])
    
    service = CarbonForecastService(db)
    forecast = service.generate_forecast(
        tenant_id=tenant_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=analysis_id,
        forecast_period="2027",
        forecast_method=ForecastMethod.MOVING_AVERAGE,
        user_id=user_id
    )
    
    assert forecast.predicted_emissions == 150.0
    assert forecast.forecast_method == ForecastMethod.MOVING_AVERAGE
    db.close()

def test_confidence_interval_generation():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers, dataset_id = setup_tenant_and_project(db)
    
    # 3 points: 100, 150, 200 -> Mean = 150. Variance = ((100-150)^2 + 0 + (200-150)^2)/3 = 5000/3 = 1666.67 -> std_dev = 40.82
    # predicted for linear = 250
    # lower_bound = 250 - 40.82 = 209.18
    # upper_bound = 250 + 40.82 = 290.82
    setup_history(db, tenant_id, workspace_id, project_id, dataset_id, [100.0, 150.0, 200.0])
    
    service = CarbonForecastService(db)
    forecast = service.generate_forecast(
        tenant_id=tenant_id,
        workspace_id=workspace_id,
        project_id=project_id,
        analysis_id=analysis_id,
        forecast_period="2027",
        forecast_method=ForecastMethod.LINEAR_TREND,
        user_id=user_id
    )
    
    assert round(forecast.lower_bound, 2) == 209.18
    assert round(forecast.upper_bound, 2) == 290.82
    assert forecast.lower_bound <= forecast.predicted_emissions <= forecast.upper_bound
    db.close()

def test_forecast_versioning():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers, dataset_id = setup_tenant_and_project(db)
    setup_history(db, tenant_id, workspace_id, project_id, dataset_id, [100.0, 150.0, 200.0])
    
    service = CarbonForecastService(db)
    f1 = service.generate_forecast(tenant_id, workspace_id, project_id, analysis_id, "2027", ForecastMethod.LINEAR_TREND, user_id)
    f2 = service.generate_forecast(tenant_id, workspace_id, project_id, analysis_id, "2027", ForecastMethod.LINEAR_TREND, user_id)
    
    # Ensure separate records exist in DB
    count = db.query(CarbonForecast).filter(CarbonForecast.tenant_id == tenant_id).count()
    assert count == 2
    assert f1.id != f2.id
    db.close()

def test_forecast_generation_append_only():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers, dataset_id = setup_tenant_and_project(db)
    setup_history(db, tenant_id, workspace_id, project_id, dataset_id, [100.0, 150.0, 200.0])
    
    service = CarbonForecastService(db)
    service.generate_forecast(tenant_id, workspace_id, project_id, analysis_id, "2027", ForecastMethod.LINEAR_TREND, user_id)
    service.generate_forecast(tenant_id, workspace_id, project_id, analysis_id, "2027", ForecastMethod.LINEAR_TREND, user_id)
    
    # Ensure they are never updated in place (both rows remain unchanged)
    forecasts = db.query(CarbonForecast).order_by(CarbonForecast.created_at.asc()).all()
    assert len(forecasts) == 2
    db.close()

def test_forecast_tenant_isolation():
    db = TestingSessionLocal()
    # Tenant A
    tenant_a, ws_a, proj_a, analysis_a, user_a, headers_a, dataset_a = setup_tenant_and_project(db, "tenant_a@company.com", "Tenant A")
    # Tenant B
    tenant_b, ws_b, proj_b, analysis_b, user_b, headers_b, dataset_b = setup_tenant_and_project(db, "tenant_b@company.com", "Tenant B")
    
    setup_history(db, tenant_b, ws_b, proj_b, dataset_b, [100.0, 150.0, 200.0])
    
    # Generate forecast for Tenant B
    service = CarbonForecastService(db)
    service.generate_forecast(tenant_b, ws_b, proj_b, analysis_b, "2027", ForecastMethod.LINEAR_TREND, user_b)
    
    # Try to GET Tenant B's forecasts as Tenant A
    res = client.get(f"/api/v1/copilot/forecasts?tenant_id={tenant_b}", headers=headers_a)
    assert res.status_code == 404
    
    # Access as Tenant B (200 OK)
    res_b = client.get(f"/api/v1/copilot/forecasts?tenant_id={tenant_b}", headers=headers_b)
    assert res_b.status_code == 200
    assert len(res_b.json()["data"]) == 1
    db.close()

def test_forecast_sorting_whitelist():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers, dataset_id = setup_tenant_and_project(db)
    db.close()
    
    # Pass invalid sort field: lower_bound (not whitelisted)
    res = client.get(
        f"/api/v1/copilot/forecasts?tenant_id={tenant_id}&sort_by=lower_bound&sort_order=asc",
        headers=headers
    )
    assert res.status_code == 200
    assert res.json()["success"] is True

def test_insufficient_history():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers, dataset_id = setup_tenant_and_project(db)
    # Only 2 points (threshold is 3)
    setup_history(db, tenant_id, workspace_id, project_id, dataset_id, [100.0, 150.0])
    
    res = client.post(
        f"/api/v1/copilot/forecasts/generate?tenant_id={tenant_id}",
        json={
            "workspace_id": str(workspace_id),
            "project_id": str(project_id),
            "analysis_id": str(analysis_id),
            "forecast_period": "2027",
            "forecast_method": "LINEAR_TREND"
        },
        headers=headers
    )
    assert res.status_code == 400
    assert "Insufficient historical data" in res.json()["errors"][0]["message"]
    
    # Check no record created
    count = db.query(CarbonForecast).filter(CarbonForecast.tenant_id == tenant_id).count()
    assert count == 0
    db.close()

def test_forecast_confidence_score():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers, dataset_id = setup_tenant_and_project(db)
    setup_history(db, tenant_id, workspace_id, project_id, dataset_id, [100.0, 150.0, 200.0])
    
    service = CarbonForecastService(db)
    forecast = service.generate_forecast(tenant_id, workspace_id, project_id, analysis_id, "2027", ForecastMethod.LINEAR_TREND, user_id)
    
    assert 0.0 <= forecast.forecast_confidence_score <= 100.0
    db.close()

def test_forecast_confidence_score_clamping():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers, dataset_id = setup_tenant_and_project(db)
    
    # Extreme variance scenario (very high standard deviation relative to mean)
    setup_history(db, tenant_id, workspace_id, project_id, dataset_id, [1.0, 10000.0, 2.0])
    
    service = CarbonForecastService(db)
    forecast = service.generate_forecast(tenant_id, workspace_id, project_id, analysis_id, "2027", ForecastMethod.LINEAR_TREND, user_id)
    
    assert 0.0 <= forecast.forecast_confidence_score <= 100.0
    db.close()

def test_invalid_forecast_method():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers, dataset_id = setup_tenant_and_project(db)
    db.close()
    
    # Schema validation will catch invalid enum values
    res = client.post(
        f"/api/v1/copilot/forecasts/generate?tenant_id={tenant_id}",
        json={
            "workspace_id": str(workspace_id),
            "project_id": str(project_id),
            "analysis_id": str(analysis_id),
            "forecast_period": "2027",
            "forecast_method": "INVALID_METHOD"
        },
        headers=headers
    )
    assert res.status_code == 422 # Pydantic enum validation failure

def test_forecast_generation_requires_analysis_ownership():
    db = TestingSessionLocal()
    # Tenant A
    tenant_a, ws_a, proj_a, analysis_a, user_a, headers_a, dataset_a = setup_tenant_and_project(db, "tenant_a@company.com", "Tenant A")
    # Tenant B
    tenant_b, ws_b, proj_b, analysis_b, user_b, headers_b, dataset_b = setup_tenant_and_project(db, "tenant_b@company.com", "Tenant B")
    
    setup_history(db, tenant_a, ws_a, proj_a, dataset_a, [100.0, 150.0, 200.0])
    setup_history(db, tenant_b, ws_b, proj_b, dataset_b, [100.0, 150.0, 200.0])
    
    # Tenant A tries to generate using Tenant B's analysis ID
    res = client.post(
        f"/api/v1/copilot/forecasts/generate?tenant_id={tenant_a}",
        json={
            "workspace_id": str(ws_a),
            "project_id": str(proj_a),
            "analysis_id": str(analysis_b), # Tenant B analysis ID
            "forecast_period": "2027",
            "forecast_method": "LINEAR_TREND"
        },
        headers=headers_a
    )
    assert res.status_code == 404
    
    # Check no forecast was created for Tenant A
    count = db.query(CarbonForecast).filter(CarbonForecast.tenant_id == tenant_a).count()
    assert count == 0
    
    # Check no audit log was created for Tenant A
    audit_count = db.query(AuditLog).filter(
        AuditLog.tenant_id == tenant_a, 
        AuditLog.action == "forecast_generated"
    ).count()
    assert audit_count == 0
    db.close()

def test_forecast_generation_requires_workspace_membership():
    db = TestingSessionLocal()
    # Tenant A
    tenant_a, ws_a, proj_a, analysis_a, user_a, headers_a, dataset_a = setup_tenant_and_project(db, "tenant_a@company.com", "Tenant A")
    # Tenant B
    tenant_b, ws_b, proj_b, analysis_b, user_b, headers_b, dataset_b = setup_tenant_and_project(db, "tenant_b@company.com", "Tenant B")
    
    # User belongs to Tenant A but tries to request with Tenant B's workspace_id
    res = client.post(
        f"/api/v1/copilot/forecasts/generate?tenant_id={tenant_a}",
        json={
            "workspace_id": str(ws_b), # Tenant B workspace
            "project_id": str(proj_a),
            "analysis_id": str(analysis_a),
            "forecast_period": "2027",
            "forecast_method": "LINEAR_TREND"
        },
        headers=headers_a
    )
    assert res.status_code == 404
    db.close()

def test_router_delegates_to_service():
    db = TestingSessionLocal()
    tenant_id, workspace_id, project_id, analysis_id, user_id, headers, dataset_id = setup_tenant_and_project(db)
    db.close()
    
    # Patch CarbonForecastService.generate_forecast
    with patch.object(CarbonForecastService, "generate_forecast") as mock_generate:
        # Create a mock CarbonForecast returned value
        mock_forecast = CarbonForecast(
            id=uuid4(),
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            project_id=project_id,
            analysis_id=analysis_id,
            forecast_period="2027",
            forecast_method="LINEAR_TREND",
            predicted_emissions=250.0,
            lower_bound=200.0,
            upper_bound=300.0,
            forecast_metadata={},
            forecast_confidence_score=90.0,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            is_deleted=False
        )
        mock_generate.return_value = mock_forecast
        
        res = client.post(
            f"/api/v1/copilot/forecasts/generate?tenant_id={tenant_id}",
            json={
                "workspace_id": str(workspace_id),
                "project_id": str(project_id),
                "analysis_id": str(analysis_id),
                "forecast_period": "2027",
                "forecast_method": "LINEAR_TREND"
            },
            headers=headers
        )
        assert res.status_code == 201
        # Verify the service was indeed called with correct parameters
        mock_generate.assert_called_once()
