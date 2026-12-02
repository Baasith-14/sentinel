from __future__ import annotations

from app.schemas.assessment import OpportunityInput
from app.services.company_verifier import verify_company
from app.services.dataset_service import export_dataset_csv, import_dataset_rows, parse_uploaded_dataset


def test_unverified_company_states_explicit_unverified_message(db_session):
    opp = OpportunityInput(company_name="Completely Unknown Ventures LLP")
    cv = verify_company(opp, url_verifications=[], db=db_session, allow_network=False)

    assert cv.verification_status == "UNVERIFIED"
    assert "Company identity could not be independently verified using the available information." in cv.summary_statement


def test_dataset_import_validation_dedup_and_export(db_session):
    csv_bytes = (
        "external_id,data_origin,label,category,title,company_name,domain,content_text,indicators,source_reference\n"
        "EXT-1,USER_SUBMITTED_DATA,SUSPICIOUS,payment,Demo Scam,BadCo,badco.xyz,"
        "\"Pay 5000 INR joining fee today to confirm offer\",fee,Manual Review\n"
        "EXT-1-DUP,USER_SUBMITTED_DATA,SUSPICIOUS,payment,Demo Scam,BadCo,badco.xyz,"
        "\"Pay 5000 INR joining fee today to confirm offer\",fee,Manual Review\n"
        "EXT-BAD,USER_SUBMITTED_DATA,UNKNOWN_LABEL,payment,Bad Row,BadCo,badco.xyz,\"Too short\",fee,Manual\n"
    ).encode("utf-8")

    rows = parse_uploaded_dataset("batch.csv", csv_bytes)
    res = import_dataset_rows(
        db=db_session,
        rows=rows,
        version_tag="v1.1-test-batch",
        dataset_name="Unit Test Batch",
        source="pytest",
        license_name="MIT",
        data_origin="USER_SUBMITTED_DATA",
    )
    assert res.total_submitted == 3
    assert res.inserted == 1
    assert res.duplicates_skipped == 1
    assert res.invalid_rows == 1

    csv_export = export_dataset_csv(db_session)
    assert "Demo Scam" in csv_export
