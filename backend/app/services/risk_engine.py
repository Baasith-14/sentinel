from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from app.schemas.assessment import (
    CompanyVerificationOut,
    FindingOut,
    OpportunityInput,
    UrlVerificationOut,
)
from app.schemas.common import ConfidenceLevel, RiskDomainCategory, SeverityLevel
from app.services.company_verifier import FREE_EMAIL_PROVIDERS, extract_email_domain
from app.services.extractors.text_normalizer import split_sentences
from app.services.url_analyzer import GENERIC_FORM_HOSTS, URL_SHORTENERS, registrable_root

# Negation & anti-scam advisory cues evaluated within the same clause/sentence
NEGATION_PREFIX_RE = re.compile(
    r"\b(no|not|never|neither|nor|without|zero|none|free of|exempt from|does not|do not|don't|"
    r"will not|won't|never ask|not required|not charged|no charges|no hidden|beware of|do not pay)\b",
    re.I,
)


@dataclass(frozen=True)
class ContextualRule:
    code: str
    category: RiskDomainCategory
    severity: SeverityLevel
    confidence: ConfidenceLevel
    title: str
    pattern: re.Pattern[str]
    negation_sensitive: bool
    explanation: str
    why_it_matters: str
    recommended_action: str


CONTEXTUAL_RULES: List[ContextualRule] = [
    # 1. Recruitment Payment Risk
    ContextualRule(
        code="PAY-001",
        category=RiskDomainCategory.RECRUITMENT_PAYMENT_RISK,
        severity=SeverityLevel.CRITICAL,
        confidence=ConfidenceLevel.HIGH,
        title="Upfront Recruitment, Registration, or Confirmation Fee",
        pattern=re.compile(
            r"\b((pay|deposit|transfer|send|remit|submit).{0,45}"
            r"(registration\s*fee|security\s*deposit|processing\s*fee|interview\s*fee|onboarding\s*fee|"
            r"confirmation\s*fee|seat\s*booking|refundable\s*deposit|joining\s*fee|kit\s*charge|portal\s*fee|"
            r"training\s*fee|certificate\s*fee|₹\s*\d[\d,]*|rs\.?\s*\d[\d,]*|\$\s*\d[\d,]*))"
            r"|(registration\s*fee|security\s*deposit|interview\s*fee|joining\s*fee|seat\s*booking\s*fee|"
            r"mandatory\s*payment|refundable\s*deposit).{0,35}(required|mandatory|applicable|payable|secure|confirm)\b",
            re.I,
        ),
        negation_sensitive=True,
        explanation=(
            "The text asks the applicant to pay a fee, deposit, or charge connected to registration, "
            "selection, onboarding, training, or securing an offer."
        ),
        why_it_matters=(
            "Requiring applicants to pay to apply, interview, train, or confirm an internship/job is one of the "
            "strongest indicators of employment fraud. Legitimate employers fund their own hiring and onboarding."
        ),
        recommended_action=(
            "Do not send any money, UPI transfer, gift card, or deposit. Independently verify the organization "
            "through its official domain and decline any fee-gated offer."
        ),
    ),
    ContextualRule(
        code="PAY-002",
        category=RiskDomainCategory.RECRUITMENT_PAYMENT_RISK,
        severity=SeverityLevel.HIGH,
        confidence=ConfidenceLevel.MEDIUM,
        title="Paid Training or Certificate Conditioned on Employment",
        pattern=re.compile(
            r"\b(mandatory|compulsory|paid).{0,25}(training|certification|certificate|course|workshop).{0,40}"
            r"(before\s*joining|to\s*get\s*(hired|selected|offer|certificate)|condition\s*of\s*employment|pay\s*for\s*certificate)\b",
            re.I,
        ),
        negation_sensitive=True,
        explanation="The recruitment process ties job/internship eligibility to completing a paid training program or paying for a certificate.",
        why_it_matters=(
            "Pay-to-intern and pay-for-certificate schemes often disguise commercial course sales or advance-fee scams as employment opportunities."
        ),
        recommended_action="Clarify in writing whether the role is genuine paid employment or a paid training product, and verify employer credentials.",
    ),

    # 2. Recruitment Process Risk
    ContextualRule(
        code="PROC-001",
        category=RiskDomainCategory.RECRUITMENT_PROCESS_RISK,
        severity=SeverityLevel.HIGH,
        confidence=ConfidenceLevel.HIGH,
        title="Guaranteed Selection or Immediate Offer Without Interview",
        pattern=re.compile(
            r"\b(100%\s*job\s*guarantee|guaranteed\s*(job|placement|internship|selection)|"
            r"direct\s*(selection|joining|offer)\s*without\s*interview|"
            r"no\s*interview\s*(required|needed)|instant\s*offer\s*letter|selected\s*without\s*interview)\b",
            re.I,
        ),
        negation_sensitive=False,
        explanation="The message promises guaranteed placement or issues an immediate offer without a standard evaluation or interview.",
        why_it_matters=(
            "Genuine employers evaluate candidates before extending offers. Skipping interviews or promising 100% guaranteed selection "
            "is commonly used to rush victims into compliance or fee payments."
        ),
        recommended_action="Verify how candidates are evaluated and insist on a verifiable live interview via official corporate channels.",
    ),

    # 3. Manipulation and Pressure Risk
    ContextualRule(
        code="MANIP-001",
        category=RiskDomainCategory.MANIPULATION_PRESSURE_RISK,
        severity=SeverityLevel.MEDIUM,
        confidence=ConfidenceLevel.HIGH,
        title="Artificial Urgency or Threat of Losing Opportunity",
        pattern=re.compile(
            r"\b((pay|respond|submit|confirm|register|act).{0,35}(within\s*\d+\s*(hours?|hrs?|minutes?|mins?)|immediately|today\s*only|right\s*now|urgently))"
            r"|(last\s*chance|limited\s*slots?\s*left|offer\s*(will\s*be\s*)?(cancelled|revoked|forfeited)|lose\s*(your|this)\s*(seat|slot|opportunity|offer))\b",
            re.I,
        ),
        negation_sensitive=True,
        explanation="The text uses high-pressure deadlines or threatens immediate revocation unless the applicant acts or pays right away.",
        why_it_matters=(
            "Artificial urgency is a classic social-engineering tactic intended to prevent applicants from verifying the company or consulting mentors."
        ),
        recommended_action="Do not rush under pressure. Take time to verify the recruiter and company independently before responding.",
    ),

    # 4. Information and Privacy Risk
    ContextualRule(
        code="PRIV-001",
        category=RiskDomainCategory.INFORMATION_PRIVACY_RISK,
        severity=SeverityLevel.HIGH,
        confidence=ConfidenceLevel.HIGH,
        title="Premature Request for Sensitive Identity or Banking Credentials",
        pattern=re.compile(
            r"\b(send|share|upload|submit|provide|enter).{0,40}"
            r"(aadhaar|aadhar|pan\s*card|ssn|social\s*security|passport\s*copy|"
            r"bank\s*account|ifsc|cvv|debit\s*card|credit\s*card|otp|upi\s*pin)\b",
            re.I,
        ),
        negation_sensitive=True,
        explanation="Sensitive national ID numbers, banking credentials, or authentication codes are requested before verified onboarding.",
        why_it_matters=(
            "Collecting government IDs or bank/OTP details prior to verified hiring exposes applicants to identity theft and financial fraud."
        ),
        recommended_action="Do not share government IDs, bank account credentials, card numbers, or OTPs before verifying the employer and signing an authentic contract.",
    ),

    # 5. Compensation and Opportunity Risk
    ContextualRule(
        code="COMP-001",
        category=RiskDomainCategory.COMPENSATION_OPPORTUNITY_RISK,
        severity=SeverityLevel.MEDIUM,
        confidence=ConfidenceLevel.MEDIUM,
        title="Unrealistic Compensation or Easy-Money Work-From-Home Claims",
        pattern=re.compile(
            r"\b(earn\s*(up\s*to\s*)?(₹\s*\d{2,3},?\d{3}|\$\s*\d{3,4})\s*(per\s*day|daily|weekly|per\s*hour|/day|/hr)|"
            r"no\s*skills?\s*(required|needed).{0,35}(high\s*(salary|stipend|income|pay)|lakhs|thousands)|"
            r"simple\s*(copy\s*paste|form\s*filling|typing|data\s*entry).{0,40}(₹|rs\.?|\$)\s*\d{4,})\b",
            re.I,
        ),
        negation_sensitive=False,
        explanation="The listing advertises unusually high pay for minimal skills or vague tasks like daily typing/form-filling.",
        why_it_matters=(
            "Disproportionately high pay for low-skill remote tasks is frequently used as bait in task scams and advance-fee recruitment schemes."
        ),
        recommended_action="Benchmark compensation against typical industry stipends for the role and confirm actual job responsibilities.",
    ),

    # 6. Communication Risk (messaging app only / off-platform)
    ContextualRule(
        code="COMM-001",
        category=RiskDomainCategory.COMMUNICATION_RISK,
        severity=SeverityLevel.MEDIUM,
        confidence=ConfidenceLevel.MEDIUM,
        title="Unofficial Messaging Channel Used for Formal Hiring",
        pattern=re.compile(
            r"\b(contact|message|dm|ping|whatsapp|telegram)\s*(us|hr|recruiter|mentor)?\s*(on|via|at)?\s*"
            r"(whatsapp|telegram)|"
            r"(interview|offer|onboarding)\s*(will\s*be\s*)?(conducted|only)\s*(on|via)\s*(whatsapp|telegram)\b",
            re.I,
        ),
        negation_sensitive=True,
        explanation="The recruitment communication directs applicants to handle formal hiring steps via WhatsApp or Telegram.",
        why_it_matters=(
            "While some startups use messaging apps for quick scheduling, conducting interviews or issuing offers solely via anonymous chat handles lacks corporate accountability."
        ),
        recommended_action="Request confirmation from an official corporate email address and verify the recruiter on the company's official channels.",
    ),
]


def _is_negated_clause(sentence: str, match_start: int, match_end: int) -> bool:
    """Inspect local context window around a match for negation or anti-scam disclaimer language."""
    window_start = max(0, match_start - 70)
    window_end = min(len(sentence), match_end + 45)
    local_slice = sentence[window_start:window_end]
    if NEGATION_PREFIX_RE.search(local_slice):
        return True
    # Also check full sentence for explicit anti-fraud disclaimers ("never charges any fee", "beware of fake calls")
    if re.search(
        r"\b(does\s+not\s+charge|do\s+not\s+charge|never\s+ask|no\s+(fee|fees|payment|deposit)\s+(is|are)\s+(required|charged)|"
        r"beware\s+of\s+(fraud|scam|fake)|scam\s+alert)\b",
        sentence,
        re.I,
    ):
        return True
    return False


def run_contextual_detection(
    opportunity: OpportunityInput,
    labeled_texts: Dict[str, str],
    url_verifications: List[UrlVerificationOut],
    company_verification: CompanyVerificationOut,
) -> Tuple[List[FindingOut], List[str]]:
    """
    Execute modular, contextual, negation-aware risk detection across all input modalities.
    Returns (findings, negated_contexts_detected).
    """
    findings: List[FindingOut] = []
    negated_contexts: List[str] = []
    seen_rule_evidence: set[Tuple[str, str]] = set()
    counter = 1

    def add_finding(
        category: RiskDomainCategory,
        severity: SeverityLevel,
        title: str,
        evidence: str,
        source: str,
        explanation: str,
        why_it_matters: str,
        confidence: ConfidenceLevel,
        recommended_action: str,
        dedup_key: Optional[str] = None,
    ) -> None:
        nonlocal counter
        key = (dedup_key or title, evidence[:120])
        if key in seen_rule_evidence:
            return
        seen_rule_evidence.add(key)
        findings.append(
            FindingOut(
                finding_id=f"FND-{counter:03d}",
                category=category.value,
                severity=severity,
                title=title,
                evidence=evidence,
                source=source,
                explanation=explanation,
                why_it_matters=why_it_matters,
                confidence=confidence,
                recommended_action=recommended_action,
            )
        )
        counter += 1

    # A. Textual & Document/OCR Contextual Rules
    for source_label, text in labeled_texts.items():
        if not text:
            continue
        for sentence in split_sentences(text):
            for rule in CONTEXTUAL_RULES:
                match = rule.pattern.search(sentence)
                if not match:
                    continue
                if rule.negation_sensitive and _is_negated_clause(sentence, match.start(), match.end()):
                    negated_contexts.append(f"[{source_label}] \"{sentence[:240]}\"")
                    continue
                add_finding(
                    category=rule.category,
                    severity=rule.severity,
                    title=rule.title,
                    evidence=sentence[:400],
                    source=source_label,
                    explanation=rule.explanation,
                    why_it_matters=rule.why_it_matters,
                    confidence=rule.confidence,
                    recommended_action=rule.recommended_action,
                    dedup_key=rule.code,
                )

    # B. Explicit Payment Requirements Field (if user explicitly filled payment_requirements)
    if opportunity.payment_requirements and opportunity.payment_requirements.strip():
        pay_text = opportunity.payment_requirements.strip()
        if NEGATION_PREFIX_RE.search(pay_text) and re.search(r"\b(no|not|zero|none|free|never)\b", pay_text, re.I):
            negated_contexts.append(f"[Payment Requirements] \"{pay_text[:240]}\"")
        else:
            add_finding(
                category=RiskDomainCategory.RECRUITMENT_PAYMENT_RISK,
                severity=SeverityLevel.HIGH,
                title="Payment Requirement Specified in Opportunity Details",
                evidence=pay_text[:400],
                source="Payment Requirements Field",
                explanation="The submitted payment requirements field indicates a monetary payment or deposit associated with the opportunity.",
                why_it_matters="Legitimate hiring processes generally do not impose upfront payments on candidates.",
                confidence=ConfidenceLevel.HIGH,
                recommended_action="Do not make any payment until the requirement and company identity are independently verified.",
                dedup_key="PAY-FIELD",
            )

    # C. Communication & Identity: Free Email Provider / Domain Mismatch
    for email_field_label, email_val in [
        ("Recruiter Email", opportunity.recruiter_email),
        ("Recruitment Email", opportunity.recruitment_email),
    ]:
        dom = extract_email_domain(email_val)
        if not dom or not email_val:
            continue
        if dom in FREE_EMAIL_PROVIDERS:
            if opportunity.company_name:
                add_finding(
                    category=RiskDomainCategory.COMMUNICATION_RISK,
                    severity=SeverityLevel.MEDIUM,
                    title="Personal/Free Webmail Used for Corporate Recruitment",
                    evidence=f"{email_val.strip()} (claimed company: {opportunity.company_name})",
                    source=email_field_label,
                    explanation=f"The contact address uses a public free webmail domain ('{dom}') rather than a domain owned by '{opportunity.company_name}'.",
                    why_it_matters=(
                        "Anyone can register a free webmail address using a company's name. While very small startups sometimes use webmail, "
                        "established organizations issue corporate emails."
                    ),
                    confidence=ConfidenceLevel.HIGH,
                    recommended_action=f"Verify this recruiter through {opportunity.company_name}'s official website before sharing documents.",
                    dedup_key=f"COMM-WEBMAIL-{dom}",
                )
        elif opportunity.website_url:
            web_check = next((u for u in url_verifications if u.url_role == "website_url"), None)
            if web_check and web_check.domain and registrable_root(dom) != registrable_root(web_check.domain):
                add_finding(
                    category=RiskDomainCategory.IDENTITY_IMPERSONATION_RISK,
                    severity=SeverityLevel.HIGH,
                    title="Recruiter Email Domain Mismatches Claimed Website Domain",
                    evidence=f"Email '{email_val.strip()}' vs. Website '{web_check.domain}'",
                    source=f"{email_field_label} & Website URL",
                    explanation=f"The recruiter email domain ('{dom}') does not match the claimed website domain ('{web_check.domain}').",
                    why_it_matters="A mismatch between recruitment email and official website domains is a frequent sign of impersonation.",
                    confidence=ConfidenceLevel.HIGH,
                    recommended_action="Contact the company via its official domain listed on its verified website to confirm the email belongs to them.",
                    dedup_key="ID-EMAIL-WEB-MISMATCH",
                )

    # D. Technical & Digital + Impersonation Findings from URL Inspection
    for uv in url_verifications:
        if uv.error_note and "blocked" in uv.error_note.lower():
            add_finding(
                category=RiskDomainCategory.TECHNICAL_DIGITAL_RISK,
                severity=SeverityLevel.HIGH,
                title="Unsafe or Internal URL Blocked During Inspection",
                evidence=f"{uv.submitted_url} ({uv.error_note})",
                source=f"URL Inspector ({uv.url_role})",
                explanation="The submitted URL pointed to an invalid, non-HTTP(S), or restricted network address and was blocked.",
                why_it_matters="Legitimate public recruitment portals use standard public HTTPS domains.",
                confidence=ConfidenceLevel.HIGH,
                recommended_action="Do not open unverified or malformed links; locate the company's careers page independently.",
                dedup_key=f"TECH-BLOCKED-{uv.url_role}",
            )
            continue

        if uv.domain and uv.domain in URL_SHORTENERS:
            add_finding(
                category=RiskDomainCategory.TECHNICAL_DIGITAL_RISK,
                severity=SeverityLevel.MEDIUM,
                title="Obfuscated Shortened URL Used in Recruitment",
                evidence=uv.submitted_url,
                source=f"URL Inspector ({uv.url_role})",
                explanation=f"The link uses URL shortener '{uv.domain}', hiding the actual destination before clicking.",
                why_it_matters="Shortened links are often used to mask phishing domains or unrelated third-party forms.",
                confidence=ConfidenceLevel.HIGH,
                recommended_action="Avoid submitting personal data through shortened links; navigate directly to the employer's official careers page.",
                dedup_key=f"TECH-SHORT-{uv.url_role}",
            )

        if uv.domain and uv.domain in GENERIC_FORM_HOSTS and uv.url_role == "application_url":
            add_finding(
                category=RiskDomainCategory.TECHNICAL_DIGITAL_RISK,
                severity=SeverityLevel.LOW,
                title="Generic Third-Party Form Used for Job Application",
                evidence=uv.submitted_url,
                source="Application URL Inspector",
                explanation=f"Applications are collected via '{uv.domain}' rather than a corporate applicant tracking system.",
                why_it_matters=(
                    "While student clubs and early startups legitimately use Google/Typeform forms, scammers also use them because "
                    "they require no domain verification."
                ),
                confidence=ConfidenceLevel.MEDIUM,
                recommended_action="Confirm the form link is published on the organization's official website or verified social page before submitting sensitive details.",
                dedup_key="TECH-GENERIC-FORM",
            )

        if uv.domain_matches_company is False and uv.technical_flags:
            for flag in uv.technical_flags:
                if "lookalike" in flag.lower() or "embeds company token" in flag.lower() or "top-level domain" in flag.lower():
                    add_finding(
                        category=RiskDomainCategory.IDENTITY_IMPERSONATION_RISK,
                        severity=SeverityLevel.HIGH,
                        title="Potential Brand Lookalike or Suspicious Domain Structure",
                        evidence=f"{uv.submitted_url} — {flag}",
                        source=f"URL Inspector ({uv.url_role})",
                        explanation=flag,
                        why_it_matters="Impersonators frequently register lookalike domains (e.g., '<brand>-careers.xyz') to deceive applicants.",
                        confidence=ConfidenceLevel.MEDIUM,
                        recommended_action="Search for the company independently and compare its official domain character-by-character.",
                        dedup_key=f"ID-LOOKALIKE-{uv.domain}",
                    )

        if not uv.https_available and uv.domain:
            add_finding(
                category=RiskDomainCategory.TECHNICAL_DIGITAL_RISK,
                severity=SeverityLevel.LOW,
                title="Unencrypted HTTP Recruitment Link",
                evidence=uv.submitted_url,
                source=f"URL Inspector ({uv.url_role})",
                explanation="The URL uses plain HTTP without TLS encryption.",
                why_it_matters="Submitting personal details over unencrypted HTTP exposes applicant data to interception.",
                confidence=ConfidenceLevel.HIGH,
                recommended_action="Do not enter personal or financial details on non-HTTPS pages.",
                dedup_key=f"TECH-NOHTTPS-{uv.url_role}",
            )

    # E. Contradictions surfaced by Company Verification against Reference Records
    for contradiction in company_verification.contradictory_information:
        if "canonical domain" in contradiction.lower():
            add_finding(
                category=RiskDomainCategory.IDENTITY_IMPERSONATION_RISK,
                severity=SeverityLevel.CRITICAL,
                title="Company Identity Contradicts Verified Reference Domain",
                evidence=contradiction,
                source="Company Verification Engine",
                explanation=contradiction,
                why_it_matters="Claiming a known organization's name while operating from an unrelated domain is a strong indicator of brand impersonation.",
                confidence=ConfidenceLevel.HIGH,
                recommended_action="Do not proceed via these contacts; verify open positions directly on the company's canonical official domain.",
                dedup_key=f"ID-REF-CONTRA-{contradiction[:40]}",
            )

    # F. Contradictory Compensation / Process Statements within the same submission
    combined_all = "\n".join(labeled_texts.values())
    if re.search(r"\bunpaid\b", combined_all, re.I) and re.search(
        r"\b(stipend|salary)\b.{0,25}(₹|rs\.?|\$)\s*[1-9][\d,]{2,}", combined_all, re.I
    ):
        add_finding(
            category=RiskDomainCategory.COMPENSATION_OPPORTUNITY_RISK,
            severity=SeverityLevel.MEDIUM,
            title="Contradictory Compensation Terms Detected",
            evidence="Submission mentions both 'unpaid' terms and a monetary stipend/salary figure.",
            source="Cross-Field Consistency Check",
            explanation="The opportunity description contains conflicting statements regarding whether the role is paid or unpaid.",
            why_it_matters="Contradictory compensation details often result from copy-pasted scam templates or misleading bait advertisements.",
            confidence=ConfidenceLevel.MEDIUM,
            recommended_action="Request clear, written clarification of compensation before accepting or signing anything.",
            dedup_key="COMP-CONTRADICTION",
        )

    return findings, negated_contexts
