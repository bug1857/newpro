import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.core.database import SessionLocal
from app.services.ocel_service import OcelGenerationService

db = SessionLocal()
analysis_id = "4127d16c-2f76-4cea-88db-b5d2b9849fce"

import uuid
ocel = OcelGenerationService(db)
try:
    res = ocel.generate_and_persist(uuid.UUID(analysis_id))
    print("Success:", "event_count" in res)
except Exception as e:
    import traceback
    traceback.print_exc()
