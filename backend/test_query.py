import os
import sys
import uuid

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.core.database import SessionLocal
from app.models.models import ScenarioSimulation
from sqlalchemy import func
from app.models.models import ScenarioType

db = SessionLocal()
analysis_id = "4127d16c-2f76-4cea-88db-b5d2b9849fce"

sim = db.query(ScenarioSimulation).filter(
    ScenarioSimulation.analysis_id == uuid.UUID(analysis_id),
    ScenarioSimulation.scenario_type == ScenarioType.PROCESS_EFFICIENCY.value,
    ScenarioSimulation.is_deleted == False,
    func.json_extract(
        ScenarioSimulation.simulation_metadata, "$.simulation_type"
    ) == "ocel_generation",
).order_by(ScenarioSimulation.created_at.desc()).first()

print("Result:", sim.id if sim else "None")
