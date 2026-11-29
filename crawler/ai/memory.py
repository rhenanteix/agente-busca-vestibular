"""Memória conversacional limitada e isolada por sessão."""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field


@dataclass(slots=True)
class MemoryEntry:
    role: str
    content: str
    created_at: float


@dataclass(slots=True)
class ConversationMemory:
    ttl_seconds: int = 1800
    max_turns: int = 8
    _sessions: dict[str, list[MemoryEntry]] = field(default_factory=dict)

    def new_session(self) -> str:
        return uuid.uuid4().hex

    def append(self, session_id: str, role: str, content: str) -> None:
        now = time.time()
        entries = [
            e for e in self._sessions.get(session_id, []) if now - e.created_at <= self.ttl_seconds
        ]
        entries.append(MemoryEntry(role=role, content=content[:2000], created_at=now))
        self._sessions[session_id] = entries[-self.max_turns :]

    def history(self, session_id: str) -> list[dict[str, str]]:
        now = time.time()
        return [
            {"role": e.role, "content": e.content}
            for e in self._sessions.get(session_id, [])
            if now - e.created_at <= self.ttl_seconds
        ]

    def clear(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)
