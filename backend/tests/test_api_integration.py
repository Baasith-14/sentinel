from __future__ import annotations

from app.core.config import get_settings


def test_health_and_dashboard_endpoints(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

    dash = client.get("/api/v1/dashboard/overview")
    assert dash.status_code == 200
    assert dash.json()["total_dataset_records"] >= 14


def test_empty_input_rejected_with_400(client):
    resp = client.post("/api/v1/assessments/analyze", json={})
    assert resp.status_code == 400


def test_unsupported_file_rejected_with_400(client):
    resp = client.post(
        "/api/v1/assessments/analyze-multimodal",
        data={"company_name": "TestCo"},
        files={"files": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert resp.status_code == 400
    assert "Unsupported file type" in resp.json()["detail"]


def test_full_assessment_lifecycle_save_retrieve_feedback_delete(client):
    create_resp = client.post(
        "/api/v1/assessments/analyze",
        json={
            "job_title": "Data Analyst Intern",
            "company_name": "Microsoft",
            "recruiter_email": "hr.microsoft.interns@gmail.com",
            "application_url": "https://forms.gle/example123",
            "message_text": "Guaranteed selection without interview. Pay $100 registration fee within 4 hours.",
        },
    )
    assert create_resp.status_code == 201
    report = create_resp.json()
    aid = report["id"]
    assert report["risk_assessment"]["risk_category"] in {"HIGH CONCERN", "CRITICAL WARNING"}
    assert "Before You Proceed" or report["before_you_proceed"]["mandatory_caution_notice"]

    # Retrieve history list and individual report
    hist = client.get("/api/v1/assessments")
    assert hist.status_code == 200
    assert any(item["id"] == aid for item in hist.json())

    detail = client.get(f"/api/v1/assessments/{aid}")
    assert detail.status_code == 200
    assert detail.json()["id"] == aid

    # Submit feedback
    fb = client.post(
        f"/api/v1/assessments/{aid}/feedback",
        json={"verdict_accuracy": "ACCURATE", "user_notes": "Caught impersonation clearly."},
    )
    assert fb.status_code == 201

    # Delete assessment
    dele = client.delete(f"/api/v1/assessments/{aid}")
    assert dele.status_code == 204
    assert client.get(f"/api/v1/assessments/{aid}").status_code == 404


def test_admin_dataset_import_requires_valid_key(client):
    unauth = client.post(
        "/api/v1/datasets/records",
        json={
            "label": "LEGITIMATE",
            "category": "Legitimate Benchmark",
            "title": "Test Role",
            "content_text": "Standard engineering internship with coding round and two interviews.",
            "source_reference": "Manual Test",
        },
    )
    assert unauth.status_code == 403

    key = get_settings().admin_api_key
    auth = client.post(
        "/api/v1/datasets/records",
        headers={"X-Admin-Key": key},
        json={
            "label": "LEGITIMATE",
            "category": "Legitimate Benchmark",
            "title": "Test Role",
            "content_text": "Standard engineering internship with coding round and two interviews.",
            "source_reference": "Manual Test",
        },
    )
    assert auth.status_code == 200
    assert auth.json()["inserted"] == 1


def test_multimodal_upload_and_ml_model_card(client):
    resp = client.post(
        "/api/v1/assessments/analyze-multimodal",
        data={"company_name": "Acme Corp", "job_title": "Intern"},
        files={"files": ("notice.txt", b"Pay Rs 3000 security deposit immediately to confirm.", "text/plain")},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert any("notice.txt" in ev["source_label"] for ev in data["evidence_records"])
    assert any("security deposit" in f["evidence"].lower() for f in data["findings"])

    card = client.get("/api/v1/knowledge-base/ml-model-card")
    assert card.status_code == 200
    assert card.json()["model_available"] is True


def test_database_failure_returns_safe_error_without_leak(client):
    from fastapi.testclient import TestClient
    from app.core.database import get_db

    def broken_db():
        raise RuntimeError("simulated db connection outage with secret_password_xyz")
        yield  # pragma: no cover

    client.app.dependency_overrides[get_db] = broken_db
    with TestClient(client.app, raise_server_exceptions=False) as safe_client:
        resp = safe_client.get("/api/v1/assessments")
    assert resp.status_code == 500
    assert "secret_password_xyz" not in resp.text

