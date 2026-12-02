from __future__ import annotations

import re
from typing import List

from app.schemas.assessment import (
    ApplicationVerificationOut,
    CompanyVerificationOut,
    OpportunityInput,
    UrlVerificationOut,
)
from app.services.url_analyzer import GENERIC_FORM_HOSTS, URL_SHORTENERS, registrable_root

SENSITIVE_PII_PATTERNS = [
    (re.compile(r"\b(aadhaar|aadhar|pan\s*card|ssn|social security|passport\s*(copy|number)|driver.?s?\s*licen[cs]e)\b", re.I),
     "Government ID / sensitive identity document requested"),
    (re.compile(r"\b(bank\s*account|ifsc|routing\s*number|iban|debit\s*card|credit\s*card|cvv|pin\s*number|upi\s*pin|otp)\b", re.I),
     "Banking, card, or authentication credential details requested"),
]


def verify_application_process(
    opportunity: OpportunityInput,
    combined_text: str,
    url_verifications: List[UrlVerificationOut],
    company_verification: CompanyVerificationOut,
) -> ApplicationVerificationOut:
    """
    Produce a strictly read-only application verification report assessing domain alignment,
    sensitive information requests, payment conditions, and process consistency.
    """
    app_check = next((u for u in url_verifications if u.url_role == "application_url"), None)
    web_check = next((u for u in url_verifications if u.url_role == "website_url"), None)

    process_findings: List[str] = []
    info_requested: List[str] = []
    payment_flags: List[str] = []
    contradictions: List[str] = []

    # Domain association check
    if app_check is None:
        domain_association = "No application URL provided."
    elif app_check.error_note and not app_check.domain:
        domain_association = f"Application URL invalid or blocked by safety policy ({app_check.error_note})."
        process_findings.append("Application link could not be parsed or safely inspected.")
    elif app_check.domain in GENERIC_FORM_HOSTS:
        domain_association = (
            f"Hosted on generic third-party form provider ({app_check.domain}) rather than an employer domain."
        )
        process_findings.append(
            "Generic form links lack corporate domain authentication and can be created anonymously."
        )
    elif app_check.domain in URL_SHORTENERS:
        domain_association = f"Shortened URL ({app_check.domain}) hides final destination."
        process_findings.append("Shortened application links obscure where applicant data is ultimately submitted.")
    elif web_check and web_check.domain and app_check.domain:
        if registrable_root(app_check.domain) == registrable_root(web_check.domain):
            domain_association = f"Application domain '{app_check.domain}' matches company website '{web_check.domain}'."
        else:
            domain_association = (
                f"Application domain '{app_check.domain}' differs from claimed website '{web_check.domain}'."
            )
            process_findings.append(
                "Application URL uses a different domain than the organization's stated website; verify official ATS usage."
            )
    elif app_check.domain_matches_company is True:
        domain_association = f"Application domain '{app_check.domain}' aligns with claimed company name."
    else:
        domain_association = (
            f"Application domain '{app_check.domain}' could not be confirmed as belonging to the claimed company."
        )

    if app_check and not app_check.accessible and app_check.domain:
        process_findings.append(
            f"Application page '{app_check.submitted_url}' was not accessible during read-only inspection."
        )

    # Information requested checks
    req_corpus = "\n".join(
        p for p in [opportunity.application_requirements, opportunity.payment_requirements, combined_text] if p
    )
    for pattern, label in SENSITIVE_PII_PATTERNS:
        if pattern.search(req_corpus):
            info_requested.append(label)

    if re.search(r"\b(resume|cv|portfolio|github|linkedin|transcript|cover letter)\b", req_corpus, re.I):
        info_requested.append("Standard application materials (resume/CV/portfolio)")

    if opportunity.payment_requirements and opportunity.payment_requirements.strip():
        if not re.search(r"\b(no|not|zero|none|without|free)\b.{0,25}\b(fee|payment|charge|deposit)\b",
                         opportunity.payment_requirements, re.I):
            payment_flags.append(f"Payment requirement field specified: '{opportunity.payment_requirements.strip()[:160]}'")

    # Contradictions from company verification or process cues
    contradictions.extend(company_verification.contradictory_information)

    if re.search(r"\b(no interview|without interview|direct selection|instant offer)\b", req_corpus, re.I):
        process_findings.append("Application flow claims immediate selection or skips standard interview evaluation.")

    if re.search(r"\b(whatsapp|telegram)\b", req_corpus, re.I) and not (opportunity.website_url or opportunity.application_url):
        process_findings.append("Recruitment communication relies on messaging apps without an official portal.")

    if payment_flags or contradictions:
        ver_status = "WARNINGS_DETECTED"
    elif app_check and app_check.accessible and app_check.domain_matches_company:
        ver_status = "ALIGNED_READ_ONLY"
    elif app_check is None and not req_corpus.strip():
        ver_status = "INSUFFICIENT_DETAILS"
    else:
        ver_status = "UNVERIFIED_EXTERNAL_PORTAL"

    return ApplicationVerificationOut(
        application_url=opportunity.application_url,
        domain_association=domain_association,
        process_findings=process_findings,
        information_requested=info_requested or ["No specific application data fields identified in provided text."],
        payment_flags=payment_flags,
        contradictions=contradictions,
        verification_status=ver_status,
    )
