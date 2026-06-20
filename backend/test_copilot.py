import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.core.database import SessionLocal
from app.models.models import Workspace, ProcessAnalysis
from fastapi.testclient import TestClient
from app.main import app
from app.core.security import create_access_token
from app.models.models import User
from datetime import timedelta
import uuid

db = SessionLocal()
ws = db.query(Workspace).first()
latest_analysis = db.query(ProcessAnalysis).filter(ProcessAnalysis.workspace_id == ws.id).order_by(ProcessAnalysis.created_at.desc()).first()

analysis_id = str(latest_analysis.id)

user = db.query(User).first()
client = TestClient(app)
token = create_access_token(str(user.id), expires_delta=timedelta(hours=1))
headers = {"Authorization": f"Bearer {token}"}

res = client.post(
    f"/api/v1/copilot/generate", 
    json={
        "workspace_id": str(ws.id), 
        "project_id": str(latest_analysis.project_id),
        "analysis_id": analysis_id,
        "request_type": "EXECUTIVE_BRIEF",
        "provider": "OLLAMA",
        "entity_type": "INSIGHT",
        "entity_id": analysis_id,
        "user_query": "Why is ESG score low?"
    }, 
    headers=headers
)

print(res.status_code)
print(res.text)
