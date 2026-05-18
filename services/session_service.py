from datetime import datetime, timedelta, timezone
from threading import RLock
from typing import Any, Dict, Optional


class InMemorySessionStore:
    """Small per-process session store for demo confirmations and clarifications.

    For production, replace this with Redis or a database-backed store. Keeping it
    isolated behind this class makes that swap straightforward.
    """

    def __init__(self, ttl_seconds: int = 600):
        self.ttl = timedelta(seconds=ttl_seconds)
        self._lock = RLock()
        self._sessions: Dict[str, Dict[str, Any]] = {}

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def get_pending(self, phone: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            session = self._sessions.get(phone)
            if not session:
                return None
            if session["expires_at"] <= self._now():
                self._sessions.pop(phone, None)
                return None
            return dict(session["pending"])

    def set_pending(self, phone: str, pending: Dict[str, Any]) -> None:
        with self._lock:
            self._sessions[phone] = {
                "pending": dict(pending),
                "expires_at": self._now() + self.ttl,
            }

    def clear(self, phone: str) -> None:
        with self._lock:
            self._sessions.pop(phone, None)
