from __future__ import annotations

import ipaddress
import socket
from pathlib import Path
from typing import Optional, Tuple
from urllib.parse import urlparse

from fastapi import Header, HTTPException, status

from app.core.config import get_settings

ALLOWED_SCHEMES = {"http", "https"}
BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
    "metadata.google.internal",
    "metadata",
}
ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".txt", ".docx", ".png", ".jpg", ".jpeg", ".webp"}


class SSRFBlockedError(Exception):
    """Raised when a URL resolves to a disallowed or unsafe destination."""


def _is_disallowed_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_public_http_url(raw_url: str, resolve_dns: bool = True) -> Tuple[str, list[str]]:
    """
    Validate that a URL uses http(s), has a valid hostname, is not an internal/private
    endpoint, and optionally verify DNS resolution does not point to private IP ranges.
    Returns (normalized_url, resolved_ips).
    """
    if not raw_url or not isinstance(raw_url, str):
        raise SSRFBlockedError("Empty or invalid URL.")

    candidate = raw_url.strip()
    if len(candidate) > 2048:
        raise SSRFBlockedError("URL exceeds maximum allowed length (2048 chars).")

    if "://" not in candidate:
        candidate = f"https://{candidate}"

    parsed = urlparse(candidate)
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise SSRFBlockedError(f"Disallowed URL scheme '{parsed.scheme}'. Only http and https are permitted.")

    if parsed.username or parsed.password:
        raise SSRFBlockedError("URLs containing embedded credentials are not permitted.")

    hostname = (parsed.hostname or "").strip().lower().rstrip(".")
    if not hostname:
        raise SSRFBlockedError("URL is missing a valid hostname.")

    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".local") or hostname.endswith(".internal"):
        raise SSRFBlockedError(f"Access to internal or reserved hostname '{hostname}' is blocked.")

    # Check direct IP literal
    try:
        literal_ip = ipaddress.ip_address(hostname)
        if _is_disallowed_ip(literal_ip):
            raise SSRFBlockedError("Direct access to private, loopback, or reserved IP addresses is blocked.")
        return candidate, [str(literal_ip)]
    except ValueError:
        pass

    if "." not in hostname:
        raise SSRFBlockedError(f"Hostname '{hostname}' is not a valid public domain.")

    resolved_ips: list[str] = []
    if resolve_dns:
        try:
            addr_info = socket.getaddrinfo(hostname, None, type=socket.SOCK_STREAM)
        except socket.gaierror:
            # DNS resolution failed (domain may not exist or network unavailable).
            return candidate, []

        for entry in addr_info:
            ip_str = entry[4][0]
            try:
                ip_obj = ipaddress.ip_address(ip_str)
            except ValueError:
                continue
            if _is_disallowed_ip(ip_obj):
                raise SSRFBlockedError(
                    f"Hostname '{hostname}' resolved to restricted IP range ({ip_str})."
                )
            if ip_str not in resolved_ips:
                resolved_ips.append(ip_str)

    return candidate, resolved_ips


def sanitize_filename(filename: Optional[str]) -> str:
    """Return a safe basename without path traversal characters."""
    if not filename:
        return "uploaded_file"
    base = Path(filename).name
    safe = "".join(ch if ch.isalnum() or ch in {".", "-", "_"} else "_" for ch in base)
    return safe[:120] or "uploaded_file"


def validate_upload_extension(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Unsupported file type '{ext or 'unknown'}'. "
                f"Allowed formats: {', '.join(sorted(ALLOWED_UPLOAD_EXTENSIONS))}."
            ),
        )
    return ext


def require_admin_key(x_admin_key: Optional[str] = Header(default=None, alias="X-Admin-Key")) -> None:
    """Protect administrative dataset mutation endpoints with a configured API key."""
    settings = get_settings()
    if not x_admin_key or x_admin_key != settings.admin_api_key:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Valid X-Admin-Key header is required for administrative dataset operations.",
        )
