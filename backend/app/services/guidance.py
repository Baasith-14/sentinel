from __future__ import annotations

from typing import List

from app.schemas.assessment import (
    ApplicationVerificationOut,
    BeforeYouProceedItem,
    BeforeYouProceedOut,
    CompanyVerificationOut,
    FindingOut,
    OpportunityInput,
    RecommendedActionsOut,
    RiskAssessmentOut,
)
from app.schemas.common import RiskCategory, RiskDomainCategory


def build_recommendations_and_guidance(
    opportunity: OpportunityInput,
    findings: List[FindingOut],
    risk_assessment: RiskAssessmentOut,
    company_verification: CompanyVerificationOut,
    application_verification: ApplicationVerificationOut,
) -> tuple[RecommendedActionsOut, BeforeYouProceedOut, str]:
    """
    Generate prioritized Recommended Actions, the 'Before You Proceed' prevention guide,
    and a concise evidence-grounded Executive Summary.
    """
    categories_hit = {f.category for f in findings}
    should_pause = risk_assessment.risk_category in {
        RiskCategory.HIGH_CONCERN,
        RiskCategory.CRITICAL_WARNING,
        RiskCategory.INSUFFICIENT_INFORMATION,
    } or bool(application_verification.payment_flags)

    if risk_assessment.risk_category == RiskCategory.CRITICAL_WARNING:
        pause_reason = (
            "Critical warning indicators (such as upfront payment demands or confirmed identity contradictions) "
            "were detected. Stop and do not proceed unless independently confirmed through verified corporate channels."
        )
    elif risk_assessment.risk_category == RiskCategory.HIGH_CONCERN:
        pause_reason = (
            "Multiple high-severity risk indicators were detected. Pause the application until each unresolved "
            "issue is clarified directly with the claimed organization."
        )
    elif risk_assessment.risk_category == RiskCategory.INSUFFICIENT_INFORMATION:
        pause_reason = (
            "Insufficient verifiable details were provided to assess legitimacy reliably. Gather the company's official "
            "website, corporate email, and full role details before sharing personal data."
        )
    elif risk_assessment.risk_category == RiskCategory.MODERATE_CONCERN:
        pause_reason = (
            "Some anomalies or unverified elements were found. Proceed cautiously and complete the verification steps below."
        )
    else:
        pause_reason = (
            "No major scam indicators were observed in the submitted evidence, though ongoing vigilance is still advised."
        )

    what_to_verify: List[str] = []
    what_to_avoid: List[str] = []
    what_to_ask: List[str] = []
    before_applying: List[str] = []
    guidance_items: List[BeforeYouProceedItem] = []

    if RiskDomainCategory.RECRUITMENT_PAYMENT_RISK.value in categories_hit or application_verification.payment_flags:
        what_to_avoid.append("Do not pay registration, onboarding, training, kit, or security deposit fees under any circumstance.")
        what_to_verify.append("Confirm directly via the employer's official careers page whether this recruitment drive actually exists.")
        what_to_ask.append("Why is a candidate payment or deposit requested when standard corporate hiring does not charge applicants?")
        guidance_items.append(
            BeforeYouProceedItem(
                trigger="Payment or Deposit Indicator Detected",
                guidance="If the recruiter requests any payment, fee, or deposit, do not pay and independently verify the company through its official website.",
                priority="CRITICAL",
            )
        )

    if (
        RiskDomainCategory.COMMUNICATION_RISK.value in categories_hit
        or RiskDomainCategory.IDENTITY_IMPERSONATION_RISK.value in categories_hit
        or company_verification.verification_status in {"CONTRADICTORY", "UNVERIFIED"}
    ):
        what_to_verify.append("Independently search for the company's official website and verify the recruiter's identity via corporate email or official LinkedIn.")
        what_to_ask.append("Can you send official interview details from a verified corporate email domain matching the company's main website?")
        guidance_items.append(
            BeforeYouProceedItem(
                trigger="Email Domain or Identity Unverified",
                guidance="If the recruiter uses an unofficial email domain or unverified identity, contact the company through its independently identified official website.",
                priority="HIGH",
            )
        )

    if RiskDomainCategory.INFORMATION_PRIVACY_RISK.value in categories_hit:
        what_to_avoid.append("Do not upload government IDs (Aadhaar/PAN/SSN/Passport), bank account details, or OTPs prior to verified hiring.")
        what_to_ask.append("Why are sensitive identity or banking documents requested before a formal interview and signed employment contract?")
        guidance_items.append(
            BeforeYouProceedItem(
                trigger="Sensitive Data Requested Prematurely",
                guidance="If the application requests sensitive documents prematurely, pause and verify the legal purpose and data controller.",
                priority="HIGH",
            )
        )

    if RiskDomainCategory.MANIPULATION_PRESSURE_RISK.value in categories_hit:
        what_to_avoid.append("Do not make rushed decisions or transfers because of countdown deadlines or threats of losing a slot.")
        guidance_items.append(
            BeforeYouProceedItem(
                trigger="Urgency or Pressure Language",
                guidance="If the recruiter pressures you to act immediately, do not let urgency prevent independent verification.",
                priority="MEDIUM",
            )
        )

    if RiskDomainCategory.RECRUITMENT_PROCESS_RISK.value in categories_hit:
        what_to_ask.append("What are the specific technical or HR interview rounds and who will conduct them?")
        before_applying.append("Expect a structured evaluation process; treat 'no interview / instant offer' claims with high skepticism.")

    if company_verification.verification_status in {"UNVERIFIED", "PARTIALLY_VERIFIED"}:
        before_applying.append(
            "Because independent company verification is incomplete, check public business registries, campus placement cells, or trusted alumni networks."
        )
        guidance_items.append(
            BeforeYouProceedItem(
                trigger="Incomplete Independent Verification",
                guidance="If the company identity cannot be verified, avoid treating the opportunity as confirmed legitimate.",
                priority="MEDIUM",
            )
        )

    # Sensible defaults so checklists are always actionable
    if not what_to_verify:
        what_to_verify.append("Confirm the exact job posting exists on the organization's official careers page.")
    if not what_to_avoid:
        what_to_avoid.append("Avoid paying any fees or sharing sensitive financial/identity credentials before formal onboarding.")
    if not what_to_ask:
        what_to_ask.append("Who is the hiring manager and what is the official interview timeline?")
    if not before_applying:
        before_applying.append("Cross-check the application URL domain character-by-character before submitting your resume.")

    if not guidance_items:
        guidance_items.append(
            BeforeYouProceedItem(
                trigger="Standard Preventive Baseline",
                guidance="Verify the recruiter through official corporate channels and monitor future messages for fee requests or sudden urgency.",
                priority="LOW",
            )
        )

    future_risk_indicators = [
        "Any subsequent request for registration, onboarding, equipment, background-check, or training fees.",
        "Sudden shift from corporate channels to anonymous WhatsApp, Telegram, or personal webmail accounts.",
        "Requests for bank credentials, card numbers, OTPs, or premature copies of national ID documents.",
        "Pressure to sign an offer or transfer funds within hours under threat of revocation.",
        "Offer letters containing mismatched domains, generic signatures, or payment instructions.",
    ]

    # Build executive summary strictly grounded in observed evidence
    comp_label = opportunity.company_name or "the submitted organization"
    title_label = opportunity.job_title or "this opportunity"
    summary_parts = [
        f"SENTINEL evaluated {title_label} ({comp_label}) with an evidence coverage of "
        f"{int(risk_assessment.evidence_coverage * 100)}% and classified the assessment as "
        f"{risk_assessment.risk_category.value} (Evidence Index: {risk_assessment.risk_score}/100, "
        f"Confidence: {risk_assessment.assessment_confidence.value})."
    ]
    if findings:
        top_titles = "; ".join(f.title for f in findings[:3])
        summary_parts.append(f"Detected {len(findings)} evidence-backed finding(s), including: {top_titles}.")
    else:
        summary_parts.append("No suspicious behavioral or technical indicators were triggered in the provided evidence.")

    if risk_assessment.negated_contexts_detected:
        summary_parts.append(
            f"Contextual analysis recognized {len(risk_assessment.negated_contexts_detected)} negated/anti-fee "
            "statement(s) and excluded them from false-positive risk triggers."
        )
    summary_parts.append(f"Company verification status: {company_verification.verification_status}.")

    recommendations = RecommendedActionsOut(
        should_pause_application=should_pause,
        pause_reason=pause_reason,
        what_to_verify=what_to_verify,
        what_to_avoid=what_to_avoid,
        what_to_ask_recruiter=what_to_ask,
        before_applying=before_applying,
    )
    before_you_proceed = BeforeYouProceedOut(
        personalized_guidance=guidance_items,
        future_risk_indicators=future_risk_indicators,
    )
    return recommendations, before_you_proceed, " ".join(summary_parts)
