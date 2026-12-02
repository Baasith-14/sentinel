from __future__ import annotations

import socket
from typing import Dict, List, Optional
from urllib.parse import urlparse

import dns.resolver
import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.db_models import VerifiedCompanyRecord
from app.schemas.assessment import (
    CompanyVerificationOut,
    OpportunityInput,
    SourceCheckOut,
    UrlVerificationOut,
)
from app.services.url_analyzer import (
    compute_domain_company_match,
    extract_domain,
    registrable_root,
)

FREE_EMAIL_PROVIDERS = {
    "gmail.com", "yahoo.com", "yahoo.co.in", "outlook.com", "hotmail.com",
    "live.com", "proton.me", "protonmail.com", "icloud.com", "aol.com",
    "rediffmail.com", "zohomail.in", "gmx.com", "yandex.com",
}


def extract_email_domain(email: Optional[str]) -> Optional[str]:
    if not email or "@" not in email:
        return None
    dom = email.strip().rsplit("@", 1)[-1].lower().strip("> ")
    return dom or None


def _lookup_dns_mx(domain: str) -> Optional[bool]:
    try:
        answers = dns.resolver.resolve(domain, "MX", lifetime=3.0)
        return len(answers) > 0
    except Exception:
        return None


def _lookup_rdap_summary(domain: str, timeout: float) -> Optional[str]:
    """Query public RDAP read-only registration summary for a domain."""
    root = registrable_root(domain)
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(f"https://rdap.org/domain/{root}")
            if resp.status_code != 200:
                return None
            data = resp.json()
            events = data.get("events", [])
            reg_date = next((e.get("eventDate") for e in events if e.get("eventAction") == "registration"), None)
            if reg_date:
                return f"RDAP registration timestamp: {reg_date[:10]} (domain: {root})"
            return f"RDAP record present for {root}"
    except Exception:
        return None


def verify_company(
    opportunity: OpportunityInput,
    url_verifications: List[UrlVerificationOut],
    db: Optional[Session] = None,
    allow_network: Optional[bool] = None,
) -> CompanyVerificationOut:
    """
    Verify claimed company identity using strictly read-only external checks (when enabled)
    and the local reference company knowledge base. Never fabricates unconfirmed facts.
    """
    settings = get_settings()
    do_network = settings.external_verification_enabled if allow_network is None else allow_network

    company_name = (opportunity.company_name or "").strip() or None
    website_check = next((u for u in url_verifications if u.url_role == "website_url"), None)
    app_check = next((u for u in url_verifications if u.url_role == "application_url"), None)
    social_check = next((u for u in url_verifications if u.url_role == "social_url"), None)

    verified: List[str] = []
    partially_verified: List[str] = []
    unverified: List[str] = []
    contradictory: List[str] = []
    unavailable: List[str] = []
    sources_checked: List[SourceCheckOut] = []

    recruiter_email = opportunity.recruiter_email or opportunity.recruitment_email
    email_domain = extract_email_domain(recruiter_email)
    website_domain = website_check.domain if website_check else None
    app_domain = app_check.domain if app_check else None

    # 1. Check Reference Knowledge Base (exact or root-domain match only; never confuse similar names)
    matched_ref: Optional[VerifiedCompanyRecord] = None
    if db is not None and (company_name or website_domain or email_domain):
        candidates = db.query(VerifiedCompanyRecord).all()
        for rec in candidates:
            name_exact = company_name and rec.company_name.lower() == company_name.lower()
            dom_exact = website_domain and registrable_root(website_domain) == registrable_root(rec.canonical_domain)
            email_dom_exact = email_domain and registrable_root(email_domain) == registrable_root(rec.canonical_domain)
            if name_exact or dom_exact or email_dom_exact:
                matched_ref = rec
                break
        sources_checked.append(
            SourceCheckOut(
                source_name="SENTINEL Reference Company Registry",
                target=company_name or website_domain or email_domain or "N/A",
                status="MATCH_FOUND" if matched_ref else "NO_EXACT_MATCH",
                detail=(
                    f"Matched reference record '{matched_ref.company_name}' ({matched_ref.canonical_domain}) "
                    f"[{matched_ref.source_reference}]."
                    if matched_ref
                    else "No exact company record in local reference registry (normal for smaller or unlisted employers)."
                ),
            )
        )

    official_domain: Optional[str] = None
    if matched_ref:
        official_domain = matched_ref.canonical_domain
        if company_name and matched_ref.company_name.lower() == company_name.lower():
            verified.append(
                f"Reference record exists for '{matched_ref.company_name}' with canonical domain '{matched_ref.canonical_domain}'."
            )
        if matched_ref.registration_info:
            verified.append(f"Reference registration note: {matched_ref.registration_info}")
        if website_domain and registrable_root(website_domain) != registrable_root(matched_ref.canonical_domain):
            contradictory.append(
                f"Submitted website domain '{website_domain}' does not match canonical domain '{matched_ref.canonical_domain}' "
                f"for '{matched_ref.company_name}'."
            )
        if email_domain and email_domain not in FREE_EMAIL_PROVIDERS:
            if registrable_root(email_domain) != registrable_root(matched_ref.canonical_domain):
                contradictory.append(
                    f"Recruiter email domain '{email_domain}' contradicts canonical domain '{matched_ref.canonical_domain}'."
                )
            else:
                verified.append(f"Recruiter email domain '{email_domain}' aligns with canonical domain.")

    # 2. Website URL Verification
    if website_check:
        official_domain = official_domain or website_check.domain
        sources_checked.append(
            SourceCheckOut(
                source_name="Submitted Website Inspection",
                target=website_check.submitted_url,
                status="ACCESSIBLE" if website_check.accessible else "UNREACHABLE",
                detail=(
                    f"HTTP {website_check.status_code}; Title: {website_check.extracted_title or 'N/A'}"
                    if website_check.accessible
                    else (website_check.error_note or "Website could not be accessed.")
                ),
            )
        )
        if website_check.accessible:
            if website_check.domain_matches_company is True:
                verified.append(
                    f"Submitted website '{website_check.domain}' was reachable (HTTP {website_check.status_code}) "
                    "and its domain aligns with the claimed company name."
                )
            elif website_check.domain_matches_company is False:
                partially_verified.append(
                    f"Website '{website_check.domain}' was reachable, but its domain does not clearly match '{company_name}'."
                )
            else:
                partially_verified.append(
                    f"Website '{website_check.domain}' was reachable (HTTP {website_check.status_code}), "
                    "but no company name was supplied to cross-check ownership."
                )

            if website_check.careers_page_found:
                verified.append("A careers/jobs/hiring link was observed on the inspected website.")
            else:
                unverified.append("No dedicated careers or recruitment page link was found on the inspected landing page.")

            if website_check.extracted_emails and email_domain:
                site_domains = {extract_email_domain(e) for e in website_check.extracted_emails}
                if email_domain in site_domains:
                    verified.append(f"Recruiter email domain '{email_domain}' matches contact email(s) listed on website.")
                elif email_domain not in FREE_EMAIL_PROVIDERS:
                    unverified.append(
                        f"Recruiter email domain '{email_domain}' was not listed among public emails found on the landing page."
                    )
        else:
            unverified.append(
                f"Submitted website '{website_check.submitted_url}' could not be accessed for content verification."
            )
    else:
        unavailable.append("Official website URL was not provided.")

    # 3. Email Domain vs Company / Website Consistency + DNS MX + RDAP
    if email_domain:
        if email_domain in FREE_EMAIL_PROVIDERS:
            contradictory.append(
                f"Recruiter uses free webmail provider '{email_domain}' instead of an official corporate domain."
            )
        else:
            if website_domain:
                if registrable_root(email_domain) == registrable_root(website_domain):
                    verified.append(f"Recruiter email domain '{email_domain}' matches website domain '{website_domain}'.")
                else:
                    contradictory.append(
                        f"Recruiter email domain '{email_domain}' does not match submitted website domain '{website_domain}'."
                    )
            elif company_name:
                match, _sim, _flags = compute_domain_company_match(email_domain, company_name)
                if match is True:
                    partially_verified.append(
                        f"Recruiter email domain '{email_domain}' aligns lexically with '{company_name}', "
                        "though no website was verified."
                    )
                elif match is False:
                    unverified.append(
                        f"Recruiter email domain '{email_domain}' does not closely match claimed company name '{company_name}'."
                    )

            if do_network:
                mx_ok = _lookup_dns_mx(email_domain)
                sources_checked.append(
                    SourceCheckOut(
                        source_name="DNS MX Lookup",
                        target=email_domain,
                        status="MX_PRESENT" if mx_ok else ("NO_MX" if mx_ok is False else "UNAVAILABLE"),
                        detail="Domain publishes mail exchanger (MX) records." if mx_ok else "Could not confirm MX records.",
                    )
                )
                if mx_ok:
                    partially_verified.append(f"Email domain '{email_domain}' has active DNS MX mail routing records.")
    else:
        unavailable.append("Recruiter / recruitment email address was not provided.")

    target_rdap_domain = website_domain or (email_domain if email_domain and email_domain not in FREE_EMAIL_PROVIDERS else None)
    if do_network and target_rdap_domain:
        rdap_info = _lookup_rdap_summary(target_rdap_domain, settings.external_http_timeout_seconds)
        sources_checked.append(
            SourceCheckOut(
                source_name="Public RDAP Domain Registry",
                target=registrable_root(target_rdap_domain),
                status="FOUND" if rdap_info else "UNAVAILABLE",
                detail=rdap_info or "RDAP registration metadata was not reachable or unavailable.",
            )
        )
        if rdap_info:
            verified.append(rdap_info)
        else:
            unavailable.append("Public domain registration timestamp (RDAP) could not be retrieved.")
    elif not target_rdap_domain:
        unavailable.append("Public domain registration check skipped (no corporate domain supplied).")

    # 4. Social / Professional Profile URL
    if social_check:
        sources_checked.append(
            SourceCheckOut(
                source_name="Social / Professional Profile URL",
                target=social_check.submitted_url,
                status="ACCESSIBLE" if social_check.accessible else "UNREACHABLE_OR_GATED",
                detail=(
                    f"HTTP {social_check.status_code}"
                    if social_check.accessible
                    else (social_check.error_note or "Profile could not be verified (many platforms block automated reads).")
                ),
            )
        )
        if social_check.accessible:
            partially_verified.append(f"Profile link '{social_check.domain}' responded (HTTP {social_check.status_code}).")
        else:
            unverified.append(
                f"Professional profile '{social_check.submitted_url}' could not be independently read or verified."
            )
    else:
        unavailable.append("Official professional/LinkedIn profile URL was not provided.")

    if not company_name:
        unavailable.append("Company name was not provided.")

    if app_domain and website_domain and registrable_root(app_domain) != registrable_root(website_domain):
        unverified.append(
            f"Application portal domain '{app_domain}' differs from company website domain '{website_domain}'."
        )

    # Determine overall verification status conservatively without fabricating or assuming fraud
    if contradictory:
        status = "CONTRADICTORY"
        summary = (
            "Conflicting company identity signals were detected between the claimed employer, contact domain, "
            "or reference records. Independently verify through the organization's official website before trusting."
        )
    elif len(verified) >= 2 and not unverified:
        status = "VERIFIED"
        summary = (
            f"Core identity indicators for '{company_name or official_domain}' aligned across inspected sources, "
            "though users should still confirm recruiter identity directly."
        )
    elif verified or partially_verified:
        status = "PARTIALLY_VERIFIED"
        summary = (
            "Some technical or reference indicators were observed, but full independent verification of the "
            "employer and recruiter identity remains incomplete."
        )
    else:
        status = "UNVERIFIED"
        summary = (
            "Company identity could not be independently verified using the available information. "
            "Note that smaller, new, or unlisted businesses may also lack public records."
        )

    return CompanyVerificationOut(
        company_name=company_name,
        official_domain=official_domain,
        verification_status=status,
        summary_statement=summary,
        verified_information=verified,
        partially_verified_information=partially_verified,
        unverified_information=unverified,
        contradictory_information=contradictory,
        information_not_available=unavailable,
        sources_checked=sources_checked,
    )
