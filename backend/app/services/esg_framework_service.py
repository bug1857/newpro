from uuid import UUID
from sqlalchemy.orm import Session
from typing import List, Optional
from fastapi import HTTPException, status
from app.models.models import EsgFramework, FrameworkMapping
from app.repositories.esg_framework_repository import EsgFrameworkRepository

class EsgFrameworkService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = EsgFrameworkRepository(db)

    def retrieve_kpi_mappings_for_framework(self, framework_name: str) -> List[FrameworkMapping]:
        framework = self.repo.get_framework_by_name(framework_name)
        if not framework:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Framework '{framework_name}' not found")
        return self.repo.get_mappings_by_framework(framework.id)

    def retrieve_framework_mappings_for_kpi(self, kpi_definition_id: UUID) -> List[FrameworkMapping]:
        return self.repo.get_mappings_by_kpi(kpi_definition_id)

    def create_framework(self, payload: dict) -> EsgFramework:
        name = payload.get("framework_name")
        version = payload.get("framework_version")
        description = payload.get("description")

        if not name or not version:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing required framework fields")

        existing = self.repo.get_framework_by_name(name)
        if existing:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Framework '{name}' already exists")

        new_fw = EsgFramework(
            framework_name=name,
            framework_version=version,
            description=description,
            is_deleted=False
        )
        return self.repo.create_framework(new_fw)

    def create_mapping(self, payload: dict) -> FrameworkMapping:
        framework_id = payload.get("framework_id")
        kpi_definition_id = payload.get("kpi_definition_id")
        framework_section = payload.get("framework_section")
        framework_principle = payload.get("framework_principle")
        framework_question = payload.get("framework_question")
        reporting_category = payload.get("reporting_category")

        if not framework_id or not kpi_definition_id or not framework_section or not framework_question or not reporting_category:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing required mapping fields")

        new_map = FrameworkMapping(
            framework_id=framework_id,
            kpi_definition_id=kpi_definition_id,
            framework_section=framework_section,
            framework_principle=framework_principle,
            framework_question=framework_question,
            reporting_category=reporting_category,
            is_deleted=False
        )
        return self.repo.create_mapping(new_map)
