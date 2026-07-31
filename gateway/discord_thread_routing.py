"""In-process redirects for Discord message-anchored task threads.

The Discord ``create_thread`` tool and live adapter run in the same gateway
process.  A successful anchored thread creation registers a short-lived route
so the current agent response lands in that thread instead of the parent
channel.  Routes are exact, bounded, and removed after successful final
delivery.
"""

from __future__ import annotations

import threading
import time

_DEFAULT_TTL_SECONDS = 15 * 60
_REDIRECTS: dict[tuple[str, str], tuple[str, float]] = {}
_LOCK = threading.Lock()


def _key(channel_id: object, message_id: object) -> tuple[str, str]:
    return str(channel_id or "").strip(), str(message_id or "").strip()


def _purge_expired(now: float) -> None:
    expired = [key for key, (_, deadline) in _REDIRECTS.items() if deadline <= now]
    for key in expired:
        _REDIRECTS.pop(key, None)


def register_thread_redirect(
    channel_id: object,
    message_id: object,
    thread_id: object,
    *,
    ttl_seconds: float = _DEFAULT_TTL_SECONDS,
) -> bool:
    """Register an exact parent-message to thread route for the active turn."""
    key = _key(channel_id, message_id)
    thread = str(thread_id or "").strip()
    if not all((*key, thread)):
        return False
    now = time.monotonic()
    with _LOCK:
        _purge_expired(now)
        _REDIRECTS[key] = (thread, now + max(0.0, float(ttl_seconds)))
    return True


def get_thread_redirect(channel_id: object, message_id: object) -> str | None:
    """Return the live redirect without consuming it."""
    key = _key(channel_id, message_id)
    if not all(key):
        return None
    now = time.monotonic()
    with _LOCK:
        _purge_expired(now)
        record = _REDIRECTS.get(key)
        return record[0] if record else None


def consume_thread_redirect(
    channel_id: object,
    message_id: object,
    expected_thread_id: object | None = None,
) -> bool:
    """Remove an exact redirect, optionally guarding its target."""
    key = _key(channel_id, message_id)
    if not all(key):
        return False
    expected = str(expected_thread_id or "").strip() or None
    now = time.monotonic()
    with _LOCK:
        _purge_expired(now)
        record = _REDIRECTS.get(key)
        if not record or (expected is not None and record[0] != expected):
            return False
        _REDIRECTS.pop(key, None)
        return True


def clear_thread_redirects() -> None:
    """Clear routes; intended for tests and orderly gateway teardown."""
    with _LOCK:
        _REDIRECTS.clear()
