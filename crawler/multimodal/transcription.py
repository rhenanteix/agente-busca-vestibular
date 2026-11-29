"""Transcrição de áudio opcional."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class TranscriptionResult:
    text: str
    provider: str
    available: bool
    reason: str


class AudioTranscriptionService:
    def __init__(self, enabled: bool = False):
        self.enabled = enabled

    def transcribe(self, audio: bytes) -> TranscriptionResult:
        if not self.enabled:
            return TranscriptionResult("", "disabled", False, "AUDIO_TRANSCRIPTION_ENABLED=false")
        return TranscriptionResult("", "not_configured", False, "Provedor de transcrição não configurado")