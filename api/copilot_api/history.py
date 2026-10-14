"""Recent questions per persona, in memory only: a convenience for the workspace, never persisted or logged."""

from __future__ import annotations

from collections import deque
from datetime import UTC, datetime
from threading import Lock

from pydantic import BaseModel

ANSWERED = "answered"


class HistoryEntry(BaseModel):
    question: str
    outcome: str
    provenance: str | None = None
    headline: str | None = None
    rows: int = 0
    at: str


class History:
    def __init__(self, size: int) -> None:
        self._size = size
        self._entries: dict[str, deque[HistoryEntry]] = {}
        self._lock = Lock()

    def add(
        self,
        persona: str,
        question: str,
        outcome: str,
        provenance: str | None = None,
        headline: str | None = None,
        rows: int = 0,
    ) -> None:
        entry = HistoryEntry(
            question=question,
            outcome=outcome,
            provenance=provenance,
            headline=headline,
            rows=rows,
            at=datetime.now(UTC).isoformat(timespec="seconds"),
        )
        with self._lock:
            self._entries.setdefault(persona, deque(maxlen=self._size)).appendleft(entry)

    def list(self, persona: str) -> list[HistoryEntry]:
        with self._lock:
            return list(self._entries.get(persona, ()))
