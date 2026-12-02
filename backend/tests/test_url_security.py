from __future__ import annotations

import pytest

from app.core.security import SSRFBlockedError, validate_public_http_url
from app.services.url_analyzer import analyze_url_safely


@pytest.mark.parametrize(
    "unsafe_url",
    [
        "http://127.0.0.1:8000/admin",
        "http://localhost/secret",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/internal",
        "http://192.168.1.1/router",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "http://user:pass@example.com",
        "http://internal-service.local/api",
    ],
)
def test_ssrf_blocks_private_internal_and_non_http_urls(unsafe_url):
    with pytest.raises(SSRFBlockedError):
        validate_public_http_url(unsafe_url, resolve_dns=False)

    res, page_text = analyze_url_safely("application_url", unsafe_url, allow_network=False)
    assert res.accessible is False
    assert page_text is None
    assert res.error_note is not None


def test_unreachable_url_never_marked_verified():
    res, _ = analyze_url_safely("website_url", "https://example-unverified-startup.xyz", company_name="Example", allow_network=False)
    assert res.accessible is False
    assert res.https_available is True
    assert "HTTPS indicates encrypted transport only" in res.https_note
    assert any("top-level domain '.xyz'" in f for f in res.technical_flags)


def test_typosquatting_and_shortener_flags():
    uv_typo, _ = analyze_url_safely("website_url", "https://micros0ft-careers.com", company_name="Microsoft", allow_network=False)
    assert uv_typo.domain_matches_company is False

    uv_short, _ = analyze_url_safely("application_url", "https://bit.ly/3fakejob", allow_network=False)
    assert any("shortener" in f.lower() for f in uv_short.technical_flags)
