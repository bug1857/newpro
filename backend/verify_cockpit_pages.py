import json
from uuid import UUID
from datetime import timedelta
from fastapi.testclient import TestClient
from app.main import app
from app.core.security import create_access_token

user_uuid_str = "3984b4bb-0959-4ef0-a819-7e4a48218aca"
token = create_access_token(user_uuid_str, expires_delta=timedelta(hours=1))
headers = {"Authorization": f"Bearer {token}"}

client = TestClient(app)

analysis_id = "520e8768-ac0f-4da0-8354-4540352ff8f1"
workspace_id = "c9c1b75fa0fc4cc8b376cd83d62a1adb"

urls = [
    f"/api/process/{analysis_id}",
    f"/api/process/{analysis_id}/conformance",
    f"/api/process/{analysis_id}/carbon-attribution",
    f"/api/v1/esg/scores?workspace_id={workspace_id}"
]

for url in urls:
    res = client.get(url, headers=headers)
    print(f"GET {url}")
    print(f"Status: {res.status_code}")
    try:
        print(f"Response: {json.dumps(res.json(), indent=2)[:500]}")
    except Exception:
        print(f"Response (text): {res.text[:500]}")
    print("-" * 50)
