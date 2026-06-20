import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.core.database import SessionLocal
from app.models.models import Workspace
from fastapi.testclient import TestClient
from app.main import app
from app.core.security import create_access_token
from app.models.models import User
from datetime import timedelta

db = SessionLocal()
ws = db.query(Workspace).first()
user = db.query(User).first()
client = TestClient(app)
token = create_access_token(str(user.id), expires_delta=timedelta(hours=1))
headers = {"Authorization": f"Bearer {token}"}
analysis_id = "4127d16c-2f76-4cea-88db-b5d2b9849fce"

print("Exporting...")
exp = client.get(f"/api/v1/ocel-interoperability/{analysis_id}/export", headers=headers)
print("Export status:", exp.status_code)
imp = client.post(f"/api/v1/ocel-interoperability/{analysis_id}/import", json=exp.json(), headers=headers)
print("Import status:", imp.status_code, imp.text)
