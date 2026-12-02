from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from app.core.config import get_settings
from app.core.security import SSRFBlockedError, validate_public_http_url
from app.schemas.assessment import UrlVerificationOut

SUSPICIOUS_TLDS = {
    "xyz", "top", "club", "click", "link", "work", "gq", "tk", "ml", "cf", "ga",
    "buzz", "icu", "cam", "rest", "zip", "mov", "support",
}

URL_SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly",
    "rebrand.ly", "cutt.ly", "rb.gy", "shorturl.at",
}

GENERIC_FORM_HOSTS = {
    "docs.google.com", "forms.gle", "forms.office.com", "typeform.com",
    "jotform.com", "airtable.com", "surveymonkey.com",
}

FREE_HOSTING_SUFFIXES = (
    ".blogspot.com", ".wordpress.com", ".wixsite.com", ".weebly.com",
    ".sites.google.com", ".carrd.co", ".000webhostapp.com", ".netlify.app",
    ".vercel.app", ".github.io", ".herokuapp.com",
)

EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


def extract_domain(url_or_host: str) -> str:
    parsed = urlparse(url_or_host if "://" in url_or_host else f"https://{url_or_host}")
    host = (parsed.hostname or "").lower().rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    return host


def registrable_root(domain: str) -> str:
    """Approximate registrable domain (handles common multi-part ccTLDs like .co.in, .co.uk)."""
    parts = [p for p in domain.split(".") if p]
    if len(parts) <= 2:
        return domain
    multi_suffixes = {"co.in", "co.uk", "org.uk", "ac.in", "edu.in", "com.au", "co.jp"}
    last_two = ".".join(parts[-2:])
    if last_two in multi_suffixes and len(parts) >= 3:
        return ".".join(parts[-3:])
    return last_two


def company_tokens(company_name: Optional[str]) -> List[str]:
    if not company_name:
        return []
    noise = {
        "inc", "ltd", "llc", "llp", "pvt", "private", "limited", "corp",
        "corporation", "technologies", "technology", "solutions", "services",
        "systems", "global", "india", "group", "labs", "studio", "the", "and",
    }
    raw = re.findall(r"[a-z0-9]+", company_name.lower())
    filtered = [t for t in raw if t not in noise and len(t) >= 2]
    return filtered or raw


def compute_domain_company_match(
    domain: str, company_name: Optional[str]
) -> Tuple[Optional[bool], Optional[float], List[str]]:
    """
    Compare a domain against a claimed company name.
    Detects direct alignment as well as subtle lookalike / typosquatting patterns.
    """
    if not company_name or not domain:
        return None, None, []

    tokens = company_tokens(company_name)
    if not tokens:
        return None, None, []

    root = registrable_root(domain)
    sld = root.split(".")[0]
    joined_company = "".join(tokens)

    flags: List[str] = []
    similarity = round(SequenceMatcher(None, sld, joined_company).ratio(), 3)

    if joined_company in sld or all(tok in sld for tok in tokens[:2]):
        if sld == joined_company or (len(tokens) >= 1 and sld.startswith(tokens[0])):
            return True, max(similarity, 0.85), flags
        # e.g. infosys-careers-portal.xyz containing brand name + extra words
        flags.append(
            f"Domain '{domain}' embeds company token '{tokens[0]}' alongside extra terms ('{sld}'); verify official ownership."
        )
        return False, similarity, flags

    # Check high similarity (possible typosquatting, e.g., g00gle vs google, microsfot vs microsoft)
    if 0.72 <= similarity < 0.99:
        flags.append(
            f"Domain root '{sld}' closely resembles '{joined_company}' (similarity {similarity:.2f}) without exact match — check for lookalike/typosquatting."
        )
        return False, similarity, flags

    return False, similarity, flags


def inspect_url_structure(domain: str, url: str) -> List[str]:
    flags: List[str] = []
    if not domain:
        return ["Unable to determine domain from URL."]

    if domain.startswith("xn--") or ".xn--" in domain:
        flags.append("Domain uses Punycode (IDN) encoding, which can mask homograph lookalike characters.")

    tld = domain.rsplit(".", 1)[-1] if "." in domain else ""
    if tld in SUSPICIOUS_TLDS:
        flags.append(f"Domain uses top-level domain '.{tld}', which has elevated abuse prevalence in phishing/scam campaigns.")

    if domain in URL_SHORTENERS:
        flags.append(f"URL uses a link shortener ({domain}), obscuring the true destination domain.")

    if domain in GENERIC_FORM_HOSTS:
        flags.append(f"Application uses generic third-party form host ({domain}) instead of a corporate applicant portal.")

    if any(domain.endswith(sfx) for sfx in FREE_HOSTING_SUFFIXES):
        flags.append(f"Domain '{domain}' is hosted on a free/public subdomain platform rather than a dedicated corporate domain.")

    labels = domain.split(".")
    if len(labels) >= 4:
        flags.append(f"URL contains deep subdomain nesting ({len(labels)} labels), sometimes used to mimic trusted brand names.")

    if re.search(r"(career|hire|hiring|offer|job|recruit|intern|verify|portal|payment)", domain) and "-" in domain:
        flags.append("Hyphenated recruitment-themed domain detected; verify whether this belongs to the claimed organization.")

    if re.match(r"^\d{1,3}(\.\d{1,3}){3}$", domain):
        flags.append("URL uses a raw IPv4 address instead of a domain name.")

    return flags


def analyze_url_safely(
    url_role: str,
    raw_url: str,
    company_name: Optional[str] = None,
    allow_network: Optional[bool] = None,
) -> Tuple[UrlVerificationOut, Optional[str]]:
    """
    Safely inspect a URL in strictly read-only mode with SSRF validation.
    Returns (UrlVerificationOut, extracted_page_text_for_analysis_or_None).
    """
    settings = get_settings()
    do_network = settings.external_verification_enabled if allow_network is None else allow_network

    try:
        normalized_url, _ips = validate_public_http_url(raw_url, resolve_dns=do_network)
    except SSRFBlockedError as exc:
        return (
            UrlVerificationOut(
                url_role=url_role,
                submitted_url=raw_url,
                normalized_url=None,
                domain=None,
                https_available=False,
                accessible=False,
                technical_flags=[f"Blocked unsafe or invalid URL: {exc}"],
                error_note=str(exc),
            ),
            None,
        )

    parsed = urlparse(normalized_url)
    domain = extract_domain(normalized_url)
    https_available = parsed.scheme.lower() == "https"
    flags = inspect_url_structure(domain, normalized_url)
    if not https_available:
        flags.append("URL uses unencrypted HTTP rather than HTTPS.")

    matches_company, sim_score, comp_flags = compute_domain_company_match(domain, company_name)
    flags.extend(comp_flags)

    result = UrlVerificationOut(
        url_role=url_role,
        submitted_url=raw_url,
        normalized_url=normalized_url,
        domain=domain,
        https_available=https_available,
        accessible=False,
        domain_matches_company=matches_company,
        domain_similarity_score=sim_score,
        technical_flags=flags,
    )

    if not do_network:
        result.error_note = "External network verification is disabled in configuration; structural checks only."
        return result, None

    redirect_chain: List[str] = []
    current_url = normalized_url
    final_response: Optional[httpx.Response] = None

    try:
        headers = {
            "User-Agent": "SENTINEL-Research-Verifier/1.0 (read-only; no-form-submit)",
            "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.5",
        }
        with httpx.Client(
            timeout=settings.external_http_timeout_seconds,
            follow_redirects=False,
            headers=headers,
        ) as client:
            for _hop in range(settings.max_url_redirects + 1):
                validate_public_http_url(current_url, resolve_dns=True)
                resp = client.get(current_url)
                if resp.is_redirect and resp.headers.get("location"):
                    next_url = urljoin(current_url, resp.headers["location"])
                    redirect_chain.append(next_url)
                    validate_public_http_url(next_url, resolve_dns=True)
                    current_url = next_url
                    continue
                final_response = resp
                break

        result.redirect_chain = redirect_chain
        if redirect_chain:
            final_domain = extract_domain(current_url)
            if registrable_root(final_domain) != registrable_root(domain):
                result.technical_flags.append(
                    f"URL redirects across domains from '{domain}' to '{final_domain}'."
                )

        if final_response is None:
            result.error_note = f"Exceeded safe redirect limit ({settings.max_url_redirects})."
            result.technical_flags.append(result.error_note)
            return result, None

        result.status_code = final_response.status_code
        result.accessible = 200 <= final_response.status_code < 400

        if not result.accessible:
            result.error_note = f"Website returned HTTP {final_response.status_code}; content could not be verified."
            return result, None

        content_type = final_response.headers.get("content-type", "").lower()
        if "html" not in content_type and "text" not in content_type:
            result.error_note = f"Non-HTML resource ({content_type or 'unknown content-type'}); skipped HTML parsing."
            return result, None

        raw_bytes = final_response.content[: settings.max_external_response_bytes]
        html_text = raw_bytes.decode(final_response.encoding or "utf-8", errors="replace")
        soup = BeautifulSoup(html_text, "html.parser")

        if soup.title and soup.title.string:
            result.extracted_title = soup.title.string.strip()[:200]

        # Remove scripts/styles before reading visible text
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        visible_text = " ".join(soup.get_text(" ").split())

        # Check for careers/jobs links
        careers_found = False
        for a in soup.find_all("a", href=True):
            href_val = (a.get("href") or "").lower()
            link_text = (a.get_text(" ") or "").lower()
            if any(k in href_val or k in link_text for k in ("career", "jobs", "hiring", "openings", "internships")):
                careers_found = True
                break
        result.careers_page_found = careers_found

        emails: Set[str] = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.lower().startswith("mailto:"):
                addr = href[7:].split("?")[0].strip()
                if EMAIL_REGEX.match(addr):
                    emails.add(addr.lower())
        for match in EMAIL_REGEX.findall(visible_text[:8000]):
            emails.add(match.lower())
        result.extracted_emails = sorted(emails)[:10]

        return result, visible_text[:4000]

    except SSRFBlockedError as exc:
        result.accessible = False
        result.error_note = f"Redirect blocked by SSRF policy: {exc}"
        result.technical_flags.append(result.error_note)
        return result, None
    except httpx.TimeoutException:
        result.accessible = False
        result.error_note = "Website request timed out; site could not be verified."
        return result, None
    except httpx.HTTPError as exc:
        result.accessible = False
        result.error_note = f"Website could not be accessed ({type(exc).__name__}); content was not verified."
        return result, None
