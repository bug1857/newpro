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

res = client.get(f"/api/v1/esg/scores?workspace_id={ws.id}", headers=headers).json()
print("Scores:", res)
