import os
import sys
import uuid
import json
from datetime import timedelta
from fastapi.testclient import TestClient

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.main import app
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.models import User, Workspace, ProcessAnalysis

db = SessionLocal()
user = db.query(User).first()
ws = db.query(Workspace).first()
client = TestClient(app)
token = create_access_token(str(user.id), expires_delta=timedelta(hours=1))
headers = {"Authorization": f"Bearer {token}"}

latest_analysis = db.query(ProcessAnalysis).filter(ProcessAnalysis.workspace_id == ws.id).order_by(ProcessAnalysis.created_at.desc()).first()
analysis_id = str(latest_analysis.id)

print(f"Analysis ID: {analysis_id}")
client.post(f"/api/v1/sustainability-conformance/{analysis_id}/calculate", headers=headers)
client.post(f"/api/v1/esg/calculate/{analysis_id}", headers=headers)

res_carbon = client.get(f"/api/v1/carbon-fitness/{analysis_id}", headers=headers).json()
print("Carbon API:", json.dumps(res_carbon, indent=2))

res_sustain = client.get(f"/api/v1/sustainability-conformance/{analysis_id}", headers=headers).json()
print("Sustain API:", json.dumps(res_sustain, indent=2))

res_esg = client.get(f"/api/v1/esg/scores", headers=headers).json()
print("ESG API:", json.dumps(res_esg, indent=2))

res_copilot = client.post(
    f"/api/v1/copilot/generate", 
    json={
        "workspace_id": str(ws.id), 
        "project_id": str(latest_analysis.project_id),
        "analysis_id": analysis_id,
        "request_type": "Insight",
        "provider": "Gemini",
        "query": "Why is ESG score low?"
    }, 
    headers=headers
).json()
print("Copilot API:", json.dumps(res_copilot, indent=2))
