"""Inteligência educacional regional."""
from .deduplication import deduplicate
from .regional_agent import RegionalEducationAgent
from .taxonomy import classify_educational, event_subcategory

__all__ = ["RegionalEducationAgent", "classify_educational", "deduplicate", "event_subcategory"]