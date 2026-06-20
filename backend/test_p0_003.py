import uuid
from app.core.database import SessionLocal
from app.models.models import ConformanceResult, EmissionHotspot
from app.services.carbon_fitness_service import CarbonFitnessService
from app.services.brsr_service import BRSRService
from app.services.ai_copilot_service import AiCopilotService
import asyncio

async def run():
    db = SessionLocal()
    analysis_id = uuid.UUID("4127d16c-2f76-4cea-88db-b5d2b9849fce")
    
    # DB
    conf = db.query(ConformanceResult).filter(ConformanceResult.analysis_id == analysis_id).first()
    db_emissions = conf.actual_emissions if conf else None
    db_fitness = conf.fitness_score if conf else None
    db_carbon = conf.carbon_fitness_score if conf else None
    
    # Service
    carb_service = CarbonFitnessService(db)
    service_res = carb_service.calculate_object_carbon_fitness(analysis_id)
    service_emissions = service_res.get("actual_emissions_kg")
    
    # Report
    brsr_service = BRSRService(db)
    report = brsr_service.generate_report(analysis_id)
    report_emissions = report["section_c"]["total_actual_emissions_kg"]
    
    # Copilot
    copilot_service = AiCopilotService(db)
    copilot_prompt = copilot_service._build_context_prompt(analysis_id)
    print("DB Emissions:", db_emissions)
    print("Service Emissions:", service_emissions)
    print("Report Emissions:", report_emissions)
    print("Copilot Prompt contains 65 kg:", "65 kg" in copilot_prompt or "65.0 kg" in copilot_prompt or "65.0" in copilot_prompt)
    print("Copilot Prompt contains 50 kg (SUP-A):", "50 kg" in copilot_prompt or "50.0" in copilot_prompt)
    print("Copilot Prompt contains 15 kg (SUP-B):", "15 kg" in copilot_prompt or "15.0" in copilot_prompt)
    print("Copilot Prompt contains 40 kg (Air):", "40 kg" in copilot_prompt or "40.0" in copilot_prompt)
    
asyncio.run(run())
