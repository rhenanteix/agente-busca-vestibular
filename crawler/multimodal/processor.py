"""Processamento multimodal de publicações autorizadas."""
from __future__ import annotations

from dataclasses import dataclass

from ..intelligence.taxonomy import classify_educational
from .ocr import OCRService
from .vision import ImageTextExtractor


@dataclass(slots=True)
class MultimodalResult:
    text: str
    categories: list[str]
    image_count: int
    ocr_confidence: float
    warnings: list[str]


class MultimodalExtractionAgent:
    def __init__(self, ocr: OCRService | None = None):
        self.extractor = ImageTextExtractor(ocr)

    def process(self, *, caption: str | None, images: list[bytes] | None = None) -> MultimodalResult:
        images = images or []
        texts = []
        confidences = []
        warnings = []
        for image in images:
            extracted = self.extractor.extract(image)
            if extracted.text:
                texts.append(extracted.text)
                confidences.append(extracted.confidence)
            else:
                warnings.append("OCR sem texto; não tratado como evidência suficiente.")
        combined = "\n".join([caption or "", *texts]).strip()
        return MultimodalResult(
            text=combined,
            categories=classify_educational(combined),
            image_count=len(images),
            ocr_confidence=max(confidences, default=0.0),
            warnings=warnings,
        )