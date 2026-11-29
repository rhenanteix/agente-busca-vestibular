"""Processamento multimodal local e opcional."""
from .ocr import MockOCRProvider, OCRService
from .processor import MultimodalExtractionAgent
from .vision import ImageTextExtractor

__all__ = ["ImageTextExtractor", "MockOCRProvider", "MultimodalExtractionAgent", "OCRService"]