"""Extração de texto de imagens."""
from __future__ import annotations

from dataclasses import dataclass

from .ocr import OCRResult, OCRService


@dataclass(slots=True)
class ImageExtraction:
    text: str
    confidence: float
    provider: str
    regions: list[dict] | None = None


class ImageTextExtractor:
    def __init__(self, service: OCRService | None = None):
        self.service = service or OCRService()

    def extract(self, image: bytes) -> ImageExtraction:
        result: OCRResult = self.service.extract(image)
        return ImageExtraction(result.text, result.confidence, result.provider, result.regions)