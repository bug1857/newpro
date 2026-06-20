from app.core.database import SessionLocal
from app.models.models import ProcessAnalysis
from app.services.brsr_service import BRSRService
from app.services.report_service import ExecutiveReportService
import uuid

db = SessionLocal()
golden_id = uuid.UUID("4127d16c-2f76-4cea-88db-b5d2b9849fce")
recent_analysis = db.query(ProcessAnalysis).filter(ProcessAnalysis.status == 'completed', ProcessAnalysis.id != golden_id).order_by(ProcessAnalysis.created_at.desc()).first()

def test_analysis(analysis_id, name):
    brsr = BRSRService(db).generate_report(analysis_id)
    brsr_emissions = brsr.get("section_c", {}).get("total_actual_emissions_kg", 0.0)
    
    try:
        exec_rep = ExecutiveReportService(db).generate_executive_report(analysis_id)
        exec_emissions = exec_rep.get("actual_emissions_kg", 0.0)
    except Exception as e:
        exec_emissions = f"ERROR: {e}"
        
    print(f"{name}: BRSR = {brsr_emissions}, EXEC = {exec_emissions}")

test_analysis(golden_id, "Golden Dataset")
if recent_analysis:
    test_analysis(recent_analysis.id, "Recent Analysis")
