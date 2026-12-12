from fastapi.testclient import TestClient

from services.api.app.main import app

client = TestClient(app)


def step(step_id: str, kind: str, **extra) -> dict:
    return {"step_id": step_id, "kind": kind, **extra}


GOOD = {
    "name": "Invoice approval",
    "trigger": "record_created",
    "steps": [
        step("fetch_invoice", "read", connector="accounting"),
        step("check_amount", "transform", depends_on=["fetch_invoice"]),
        step("manager_approval", "approval", depends_on=["check_amount"]),
        step("pay_vendor", "payment", connector="bank", impact="financial", depends_on=["manager_approval"],
             idempotency_key="invoice:{invoice_id}", retry={"max_attempts": 3}),
        step("notify_team", "notify", connector="slack", depends_on=["pay_vendor"], idempotency_key="notify:{invoice_id}",
             config={"api_token": "secret://slack_bot"}),
    ],
}


def lint(body: dict) -> dict:
    response = client.post("/api/workflows/lint", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def rules(result: dict) -> set[str]:
    return {f["rule"] for f in result["findings"]}


def test_clean_definition_allows_dry_run_with_order() -> None:
    result = lint(GOOD)
    assert result["dry_run_allowed"] is True
    assert result["findings"] == []
    assert result["execution_order"] == ["fetch_invoice", "check_amount", "manager_approval", "pay_vendor", "notify_team"]
    assert result["approval_gates"] == ["manager_approval"]


def test_payment_without_approval_or_idempotency_is_blocked() -> None:
    body = {**GOOD, "steps": [
        step("fetch_invoice", "read", connector="accounting"),
        step("pay_vendor", "payment", connector="bank", depends_on=["fetch_invoice"], retry={"max_attempts": 10}),
    ]}
    result = lint(body)
    assert result["dry_run_allowed"] is False
    assert {"missing-approval", "missing-idempotency-key", "unbounded-retry"} <= rules(result)


def test_cycles_unknown_refs_and_inline_secrets() -> None:
    body = {"name": "Broken", "trigger": "manual", "steps": [
        step("a_step", "transform", depends_on=["b_step"]),
        step("b_step", "transform", depends_on=["a_step", "ghost"]),
        step("push", "write", connector="crm", idempotency_key="k", config={"password": "hunter2"},
             on_failure="compensate", compensation_step="undo"),
    ]}
    result = lint(body)
    assert {"dependency-cycle", "unknown-dependency", "inline-secret", "unknown-compensation"} <= rules(result)
    assert result["execution_order"] == []


def test_continue_after_external_failure_is_a_warning_only() -> None:
    steps = [dict(s) for s in GOOD["steps"]]
    steps[4] = {**steps[4], "on_failure": "continue"}
    result = lint({**GOOD, "steps": steps})
    assert result["dry_run_allowed"] is True
    assert [f["severity"] for f in result["findings"]] == ["warning"]


def test_schema_rejects_bad_ids_and_unknown_fields() -> None:
    assert client.post("/api/workflows/lint", json={**GOOD, "steps": [step("Bad Id", "read", connector="x")]}).status_code == 422
    assert client.post("/api/workflows/lint", json={**GOOD, "activate": True}).status_code == 422
