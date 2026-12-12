import copy

from fastapi.testclient import TestClient

from services.api.app.main import app
from services.api.tests.test_lint import GOOD, step

client = TestClient(app)
APPROVED = {"manager_approval": {"approver": "Dana Ops", "decision": "approved"}}


def run(definition: dict = GOOD, **extra) -> dict:
    response = client.post("/api/workflows/dry-run", json={"definition": definition, **extra})
    assert response.status_code == 200, response.text
    return response.json()


def statuses(result: dict) -> dict[str, str]:
    return {s["step_id"]: s["status"] for s in result["steps"]}


def test_approved_run_completes_with_stub_outputs_and_audit() -> None:
    result = run(approvals=APPROVED, trigger_payload={"invoice_id": "INV-1"})
    assert result["outcome"] == "completed"
    assert set(statuses(result).values()) == {"succeeded"}
    assert result["would_be_external_calls"] == {"internal": 1, "customer": 0, "financial": 1}
    pay = next(s for s in result["steps"] if s["step_id"] == "pay_vendor")
    assert pay["inputs"]["upstream"] == {"manager_approval": {"approved_by": "Dana Ops"}}
    assert pay["idempotency_key"].endswith(":invoice:{invoice_id}")
    events = [e["event"] for e in result["audit_log"]]
    assert events[0] == "run_started" and events[-1] == "run_finished"
    assert [e["seq"] for e in result["audit_log"]] == list(range(1, len(events) + 1))


def test_missing_approval_waits_and_blocks_downstream() -> None:
    result = run()
    assert result["outcome"] == "waiting_for_approval"
    assert statuses(result)["pay_vendor"] == "blocked"
    assert result["would_be_external_calls"]["financial"] == 0


def test_rejection_stops_payment() -> None:
    result = run(approvals={"manager_approval": {"approver": "Dana Ops", "decision": "rejected"}})
    assert result["outcome"] == "rejected"
    assert statuses(result)["manager_approval"] == "rejected"
    assert statuses(result)["pay_vendor"] == "blocked"


def test_retries_recover_within_limit() -> None:
    result = run(approvals=APPROVED, stub_failures={"pay_vendor": 2})
    pay = next(s for s in result["steps"] if s["step_id"] == "pay_vendor")
    assert pay["status"] == "succeeded" and pay["attempts"] == 3


def test_exhausted_retries_halt_the_run() -> None:
    result = run(approvals=APPROVED, stub_failures={"pay_vendor": 3})
    assert result["outcome"] == "halted"
    assert statuses(result)["pay_vendor"] == "failed"
    assert statuses(result)["notify_team"] == "not_run"


def test_compensation_runs_on_failure() -> None:
    definition = copy.deepcopy(GOOD)
    definition["steps"][3].update(on_failure="compensate", compensation_step="refund")
    definition["steps"].append(step("refund", "payment", connector="bank", impact="financial",
                                    idempotency_key="refund:{invoice_id}", depends_on=["manager_approval"]))
    ok = run(definition, approvals=APPROVED)
    assert statuses(ok)["refund"] == "skipped"
    failed = run(definition, approvals=APPROVED, stub_failures={"pay_vendor": 5})
    assert statuses(failed)["refund"] == "compensated"
    assert failed["outcome"] == "halted"


def test_lint_errors_reject_the_dry_run() -> None:
    bad = {"name": "Bad", "trigger": "manual", "steps": [step("pay", "payment", connector="bank", impact="financial")]}
    response = client.post("/api/workflows/dry-run", json={"definition": bad})
    assert response.status_code == 422
    assert response.json()["detail"]["lint"]["dry_run_allowed"] is False
