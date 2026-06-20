import asyncio
from app.services.brsr_service import BRSRService
from motor.motor_asyncio import AsyncIOMotorClient

async def main():
    # Assuming standard mongo connection for testing
    client = AsyncIOMotorClient("mongodb://localhost:27017")
    db = client["sustainability_db"] # Guessing the DB name, might need to adjust
    # Try to initialize service, might need more dependencies
    try:
        service = BRSRService(db) # We need to check BRSRService init
        res = await service.generate_report("4127d16c-2f76-4cea-88db-b5d2b9849fce")
        print(res)
    except Exception as e:
        print(f"Error: {e}")

asyncio.run(main())
