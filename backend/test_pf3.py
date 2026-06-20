import os
import sys
import uuid

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.core.database import SessionLocal
from app.models.models import ScenarioSimulation

db = SessionLocal()
analysis_id = "aa639bae-06c6-4a2c-ab17-b38bf8b07048"

sim = db.query(ScenarioSimulation).filter(
    ScenarioSimulation.analysis_id == uuid.UUID(analysis_id),
    ScenarioSimulation.scenario_type == "PROCESS_EFFICIENCY"
).order_by(ScenarioSimulation.created_at.desc()).first()

if sim:
    data = sim.simulation_metadata
    for obj in data.get("objects", []):
        obj_type = obj.get("object_type")
        events = sorted(obj.get("events", []), key=lambda e: e["timestamp"])
        activities = [e["activity"] for e in events]
        print(f"Type: {obj_type}, ID: {obj.get('object_id')}, Events: {activities}, Fitness: {obj.get('fitness')}")
