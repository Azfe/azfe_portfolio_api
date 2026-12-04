"""
Admin API key protection.

The portfolio has a single administrator, so write access is protected with a
shared secret sent in the ``X-Admin-Key`` header instead of user accounts.

Access rules (secure by default — new endpoints are protected automatically):

- ``GET``/``HEAD`` requests are public, except private resources
  (``/contact-messages``), which require the key.
- ``POST``, ``PUT``, ``PATCH`` and ``DELETE`` require the key, except the
  public writes listed in ``_PUBLIC_WRITES`` (the contact form).
- If ``ADMIN_API_KEY`` is not configured, protected requests are rejected
  (fail closed), so a missing variable never leaves the API open.
"""

import logging
import secrets

from fastapi import Request, Security
from fastapi.security import APIKeyHeader

from app.config import settings as settings_module
from app.shared.shared_exceptions import UnauthorizedException

logger = logging.getLogger(__name__)

ADMIN_API_KEY_HEADER = "X-Admin-Key"

_WRITE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})

# Resources whose reads expose private data (names and emails of visitors).
_PRIVATE_PREFIXES = ("/contact-messages",)

# Writes that anonymous visitors must be able to perform.
_PUBLIC_WRITES = frozenset({("POST", "/contact-messages")})

admin_api_key_header = APIKeyHeader(
    name=ADMIN_API_KEY_HEADER,
    auto_error=False,
    description="Clave de administrador para endpoints de escritura y privados.",
)


def _api_relative_path(request: Request) -> str:
    """Return the request path without the API version prefix or trailing slash."""
    prefix = settings_module.settings.API_V1_PREFIX
    path = request.url.path.rstrip("/")
    if path.startswith(prefix):
        path = path[len(prefix) :]
    return path or "/"


def requires_admin(method: str, path: str) -> bool:
    """Decide whether a request (method + API-relative path) needs the admin key."""
    method = method.upper()
    if (method, path) in _PUBLIC_WRITES:
        return False
    if method in _WRITE_METHODS:
        return True
    return any(path == p or path.startswith(f"{p}/") for p in _PRIVATE_PREFIXES)


async def require_admin_for_protected_routes(
    request: Request,
    api_key: str | None = Security(admin_api_key_header),
) -> None:
    """
    Router-level dependency enforcing the admin API key on protected routes.

    Raises:
        UnauthorizedException: If the route is protected and the key is
            missing, wrong, or not configured on the server (→ 401).
    """
    if not requires_admin(request.method, _api_relative_path(request)):
        return

    expected = settings_module.settings.ADMIN_API_KEY
    if not expected:
        logger.warning(
            "ADMIN_API_KEY is not configured: rejecting protected request %s %s",
            request.method,
            request.url.path,
        )
        raise UnauthorizedException("Invalid or missing admin API key")

    if not api_key or not secrets.compare_digest(
        api_key.encode("utf-8"), expected.encode("utf-8")
    ):
        raise UnauthorizedException("Invalid or missing admin API key")
