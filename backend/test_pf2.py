import os
import sys
import json
import uuid

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.core.database import SessionLocal
from app.models.models import ScenarioSimulation

db = SessionLocal()
analysis_id = "aa639bae-06c6-4a2c-ab17-b38bf8b07048"

sims = db.query(ScenarioSimulation).filter(
    ScenarioSimulation.analysis_id == uuid.UUID(analysis_id)
).all()

for sim in sims:
    print(f"Type: {sim.scenario_type}")
