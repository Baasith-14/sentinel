from __future__ import annotations

from app.schemas.assessment import OpportunityInput
from app.schemas.common import RiskCategory, RiskDomainCategory
from app.services.orchestrator import run_assessment_pipeline


def test_explicit_payment_and_urgency_detected_with_evidence(db_session):
    opp = OpportunityInput(
        job_title="Software Intern",
        company_name="Acme Digital",
        message_text=(
            "Congratulations! You are selected without interview. "
            "Pay ₹2,500 registration fee within 6 hours or lose your slot forever."
        ),
    )
    report = run_assessment_pipeline(opp, db=db_session, allow_network=False, persist=False)

    assert report.risk_assessment.risk_category in {RiskCategory.HIGH_CONCERN, RiskCategory.CRITICAL_WARNING}
    categories = {f.category for f in report.findings}
    assert RiskDomainCategory.RECRUITMENT_PAYMENT_RISK.value in categories
    assert RiskDomainCategory.RECRUITMENT_PROCESS_RISK.value in categories
    assert RiskDomainCategory.MANIPULATION_PRESSURE_RISK.value in categories
    assert any("₹2,500" in f.evidence for f in report.findings)


def test_negated_payment_statement_not_flagged_as_payment_scam(db_session):
    opp = OpportunityInput(
        job_title="Backend Engineering Intern",
        company_name="Stripe",
        website_url="https://stripe.com/jobs",
        recruiter_email="university@stripe.com",
        job_description=(
            "We are hiring Backend Engineering Interns for our summer cohort. "
            "The selection process includes an online coding test and two technical interviews. "
            "Applicants are not required to pay any registration fee at any stage. "
            "Beware of scammers asking for registration fee or deposits; we never charge fees."
        ),
    )
    report = run_assessment_pipeline(opp, db=db_session, allow_network=False, persist=False)

    payment_findings = [
        f for f in report.findings if f.category == RiskDomainCategory.RECRUITMENT_PAYMENT_RISK.value
    ]
    assert len(payment_findings) == 0
    assert len(report.risk_assessment.negated_contexts_detected) >= 1
    assert report.risk_assessment.risk_category == RiskCategory.LOW_CONCERN


def test_company_impersonation_and_domain_mismatch(db_session):
    opp = OpportunityInput(
        job_title="System Engineer Intern",
        company_name="Infosys",
        recruiter_email="infosys.hr.careers@gmail.com",
        website_url="https://infosys-careers-portal.xyz",
        application_url="http://infosys-careers-portal.xyz/apply",
        job_description="Send your Aadhaar card and PAN card details immediately.",
    )
    report = run_assessment_pipeline(opp, db=db_session, allow_network=False, persist=False)

    assert report.company_verification.verification_status == "CONTRADICTORY"
    categories = {f.category for f in report.findings}
    assert RiskDomainCategory.IDENTITY_IMPERSONATION_RISK.value in categories
    assert RiskDomainCategory.INFORMATION_PRIVACY_RISK.value in categories
    assert RiskDomainCategory.COMMUNICATION_RISK.value in categories


def test_legitimate_unfamiliar_short_company_not_classified_as_high_risk(db_session):
    opp = OpportunityInput(
        job_title="Junior Data Intern",
        company_name="Banyan Route Logistics",
        recruiter_email="hr@banyanroute.in",
        job_description=(
            "3-month paid internship in Bengaluru supporting operations analytics. "
            "Apply with your resume and attend two interview rounds with our team."
        ),
    )
    report = run_assessment_pipeline(opp, db=db_session, allow_network=False, persist=False)

    assert len(report.findings) == 0
    assert report.risk_assessment.risk_category in {RiskCategory.LOW_CONCERN, RiskCategory.INSUFFICIENT_INFORMATION}
    assert report.company_verification.verification_status in {"UNVERIFIED", "PARTIALLY_VERIFIED"}


def test_insufficient_information_not_labeled_low_concern(db_session):
    opp = OpportunityInput(
        job_title="Internship",
        message_text="DM for details.",
    )
    report = run_assessment_pipeline(opp, db=db_session, allow_network=False, persist=False)
    assert report.risk_assessment.risk_category == RiskCategory.INSUFFICIENT_INFORMATION


def test_contradictory_compensation_detected(db_session):
    opp = OpportunityInput(
        job_title="Marketing Intern",
        company_name="NovaTest Labs",
        job_description="This is an unpaid internship for 3 months with a guaranteed stipend of ₹25,000 per month.",
    )
    report = run_assessment_pipeline(opp, db=db_session, allow_network=False, persist=False)
    assert any("Contradictory Compensation" in f.title for f in report.findings)


def test_long_description_handled_gracefully(db_session):
    long_body = ("We conduct two technical interviews and review your GitHub portfolio. " * 250).strip()
    opp = OpportunityInput(
        job_title="Research Intern",
        company_name="Kestrel Civic Lab",
        recruiter_email="talent@kestrelcivic.org",
        job_description=long_body,
    )
    report = run_assessment_pipeline(opp, db=db_session, allow_network=False, persist=False)
    assert report.risk_assessment.risk_category == RiskCategory.LOW_CONCERN
