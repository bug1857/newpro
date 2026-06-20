import os
import sys
import uuid
import json

sys.path.append("/Users/rudrapratapsingh/Desktop/newpro/backend")
from app.core.database import SessionLocal
from app.models.models import ScenarioSimulation

db = SessionLocal()
analysis_id = "aa639bae-06c6-4a2c-ab17-b38bf8b07048"

sim = db.query(ScenarioSimulation).filter(
    ScenarioSimulation.analysis_id == uuid.UUID(analysis_id),
    ScenarioSimulation.scenario_type == "PROCESS_EFFICIENCY",
).all()

for s in sim:
    data = s.simulation_metadata
    if data.get("simulation_type") == "object_conformance":
        for obj in data.get("objects", []):
            events = sorted(obj.get("events", []), key=lambda e: e["timestamp"])
            acts = [e["activity"] for e in events]
            print(f"{obj['object_type']}: {acts} -> Fitness: {obj['fitness_score']}")
