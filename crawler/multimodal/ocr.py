"""OCR local com provedores substituíveis."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(slots=True)
class OCRResult:
    text: str
    confidence: float
    provider: str
    regions: list[dict] | None = None


class OCRProvider(Protocol):
    name: str
    available: bool
    reason: str

    def extract(self, image: bytes, *, languages: str = "por") -> OCRResult:
        ...


class MockOCRProvider:
    name = "mock"
    available = True
    reason = "OCR sintético para testes."

    def extract(self, image: bytes, *, languages: str = "por") -> OCRResult:
        return OCRResult(text="Oficina gratuita de tecnologia", confidence=0.9, provider=self.name)


class TesseractOCRProvider:
    name = "tesseract"
    available = False
    reason = "Pytesseract/Tesseract não instalado; configure OCR_PROVIDER=tesseract."

    def extract(self, image: bytes, *, languages: str = "por") -> OCRResult:
        raise RuntimeError(self.reason)


class OCRService:
    def __init__(self, provider: OCRProvider | None = None):
        self.provider = provider or MockOCRProvider()

    def extract(self, image: bytes, *, languages: str = "por") -> OCRResult:
        if not self.provider.available:
            return OCRResult(text="", confidence=0.0, provider=self.provider.name)
        return self.provider.extract(image, languages=languages)