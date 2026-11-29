"""Registro e escopo regional."""
from .institutions import get_institution, list_institutions
from .municipalities import list_municipios
from .scope import classify_regional, is_public_scope, is_regional_municipio, load_region

__all__ = [
    "classify_regional",
    "get_institution",
    "is_public_scope",
    "is_regional_municipio",
    "list_institutions",
    "list_municipios",
    "load_region",
]