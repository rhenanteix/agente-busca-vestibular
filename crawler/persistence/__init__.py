"""Camada de persistência da Fase 2."""
from .database import create_all_for_tests, create_db_engine, database_url, session_scope
from .models import Base
from .repositories import (
    BolsaRepository,
    CalendarioRepository,
    CampusRepository,
    CourseRepository,
    DocumentoRepository,
    EventoRepository,
    FonteRepository,
    InstitutionRepository,
    JobRepository,
    Page,
    ProcessoRepository,
    Repository,
)

__all__ = [
    "Base",
    "BolsaRepository",
    "CalendarioRepository",
    "CampusRepository",
    "CourseRepository",
    "DocumentoRepository",
    "EventoRepository",
    "FonteRepository",
    "InstitutionRepository",
    "JobRepository",
    "Page",
    "ProcessoRepository",
    "Repository",
    "create_all_for_tests",
    "create_db_engine",
    "database_url",
    "session_scope",
]