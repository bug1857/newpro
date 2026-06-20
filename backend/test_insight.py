import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.core.database import SessionLocal
from app.models.models import Workspace, ProcessAnalysis, AiInsight

db = SessionLocal()
ws = db.query(Workspace).first()
latest_analysis = db.query(ProcessAnalysis).filter(ProcessAnalysis.workspace_id == ws.id).order_by(ProcessAnalysis.created_at.desc()).first()

analysis_id = str(latest_analysis.id)
insight = db.query(AiInsight).filter(AiInsight.analysis_id == analysis_id).first()

if insight:
    print(f"Insight ID: {insight.id}")
else:
    print("No insight found for this analysis.")
