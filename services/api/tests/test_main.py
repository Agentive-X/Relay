from fastapi.testclient import TestClient

from services.api.app.main import app

client = TestClient(app)


def test_health_and_template_endpoints() -> None:
    assert client.get("/api/health").json() == {"status": "ok"}

    response = client.get("/api/templates")

    assert response.status_code == 200
    assert len(response.json()) == 3
    assert response.json()[0]["workflow_id"] == "invoice_review"


def test_simulation_endpoint_reports_no_executed_effects() -> None:
    response = client.post(
        "/api/simulate",
        json={
            "workflow_id": "invoice_review",
            "scenario_id": "policy_exception",
            "invoice_approval_threshold_cents": 500_000,
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "approval_required"
    assert response.json()["effects_executed"] is False
    assert "nothing is executed" in " ".join(response.json()["limitations"])


def test_api_rejects_unknown_workflows_extra_fields_and_unsafe_thresholds() -> None:
    unknown_workflow = client.post(
        "/api/simulate",
        json={"workflow_id": "arbitrary_code", "scenario_id": "happy_path"},
    )
    extra_field = client.post(
        "/api/simulate",
        json={
            "workflow_id": "invoice_review",
            "scenario_id": "happy_path",
            "command": "echo unsafe",
        },
    )
    unsafe_threshold = client.post(
        "/api/simulate",
        json={
            "workflow_id": "invoice_review",
            "invoice_approval_threshold_cents": 1,
        },
    )

    assert unknown_workflow.status_code == 422
    assert extra_field.status_code == 422
    assert unsafe_threshold.status_code == 422
