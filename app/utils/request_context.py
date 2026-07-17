"""Per-request contextvars — populated by middleware, read anywhere downstream.

Currently exposes only the caller's public base URL (scheme + host + optional
port). This lets deep serializer code build absolute asset URLs that reflect
how the client actually reached the API, without threading the Request object
through every service function.

Uvicorn must be started with ``proxy_headers=True`` for base URL to reflect
the original scheme/host when the app is behind nginx or another TLS-terminating
reverse proxy — see run.py.
"""

from __future__ import annotations

from contextvars import ContextVar


_public_base_url: ContextVar[str | None] = ContextVar("_public_base_url", default=None)


def set_public_base_url(url: str | None) -> None:
    """Set the base origin (e.g. ``https://example.com``) for this request."""
    _public_base_url.set(url)


def get_public_base_url() -> str | None:
    """Return the origin captured for the current request, or None outside one."""
    return _public_base_url.get()
