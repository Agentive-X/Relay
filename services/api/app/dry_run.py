"""Dry-run executor for linted workflow definitions.

Every connector is a stub: nothing leaves the process. The run records what
each step would receive and return, simulated retries and failures, approval
decisions, and an ordered audit log, so an owner can review behaviour before
activation.
"""

from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from .lint import LintResult, WorkflowDefinition, WorkflowStep, lint_workflow

StepStatus = Literal[
    "succeeded", "failed", "skipped", "blocked", "rejected", "compensated", "not_run"
]

EXTERNAL_KINDS = {"write", "notify", "payment"}


class ApprovalDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approver: str = Field(min_length=2, max_length=80)
    decision: Literal["approved", "rejected"]


class DryRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    definition: WorkflowDefinition
    trigger_payload: dict[str, str | int | float | bool] = Field(default={}, max_length=30)
    # Simulated approval decisions keyed by approval step id. Missing = still waiting.
    approvals: dict[str, ApprovalDecision] = Field(default={}, max_length=50)
    # How many times each step's stub connector fails before succeeding.
    stub_failures: dict[str, int] = Field(default={}, max_length=50)


class StepRecord(BaseModel):
    step_id: str
    kind: str
    connector: str | None
    status: StepStatus
    attempts: int
    idempotency_key: str | None
    inputs: dict[str, Any]
    output: dict[str, Any] | None
    note: str


class AuditEvent(BaseModel):
    seq: int
    step_id: str | None
    event: str
    detail: str


class DryRunResult(BaseModel):
    run_id: str
    name: str
    outcome: Literal["completed", "halted", "waiting_for_approval", "rejected"]
    steps: list[StepRecord]
    would_be_external_calls: dict[str, int]
    audit_log: list[AuditEvent]
    limitations: list[str]


class DryRunRejected(Exception):
    def __init__(self, lint: LintResult):
        super().__init__("Workflow failed lint; fix errors before a dry run.")
        self.lint = lint


DRY_RUN_LIMITATIONS = [
    "Connectors are stubs: no external system was called and outputs are placeholders.",
    "Retry timing is not simulated; attempts are counted, backoff is not waited.",
    "A successful dry run does not activate the workflow; a named owner must approve activation.",
]


class _Run:
    def __init__(self, request: DryRunRequest, run_id: str):
        self.request = request
        self.run_id = run_id
        self.steps = {s.step_id: s for s in request.definition.steps}
        self.records: dict[str, StepRecord] = {}
        self.audit: list[AuditEvent] = []
        self.external: dict[str, int] = {"internal": 0, "customer": 0, "financial": 0}

    def log(self, step_id: str | None, event: str, detail: str) -> None:
        self.audit.append(AuditEvent(seq=len(self.audit) + 1, step_id=step_id, event=event, detail=detail))

    def record(self, step: WorkflowStep, status: StepStatus, attempts: int, inputs: dict[str, Any],
               output: dict[str, Any] | None, note: str) -> None:
        key = f"{self.run_id}:{step.idempotency_key}" if step.idempotency_key else None
        self.records[step.step_id] = StepRecord(
            step_id=step.step_id, kind=step.kind, connector=step.connector, status=status,
            attempts=attempts, idempotency_key=key, inputs=inputs, output=output, note=note,
        )
        self.log(step.step_id, status, note)

    def inputs_for(self, step: WorkflowStep) -> dict[str, Any]:
        upstream = {
            dep: self.records[dep].output for dep in step.depends_on
            if dep in self.records and self.records[dep].output is not None
        }
        return {"trigger": dict(self.request.trigger_payload), "upstream": upstream, "config": dict(step.config)}

    def call_stub(self, step: WorkflowStep, inputs: dict[str, Any]) -> tuple[bool, int, dict[str, Any] | None]:
        failures = max(0, self.request.stub_failures.get(step.step_id, 0))
        allowed = step.retry.max_attempts
        attempts = min(failures + 1, allowed)
        for attempt in range(1, attempts + 1):
            failed = attempt <= failures
            self.log(step.step_id, "attempt", f"Attempt {attempt}/{allowed} {'failed (stub)' if failed else 'succeeded (stub)'}.")
        if failures >= allowed:
            return False, attempts, None
        if step.kind in EXTERNAL_KINDS:
            self.external[step.impact] += 1
        output = {"stub": step.connector or step.kind, "kind": step.kind, "received_keys": sorted(inputs["upstream"])}
        return True, attempts, output


def dry_run(request: DryRunRequest) -> DryRunResult:
    lint = lint_workflow(request.definition)
    if not lint.dry_run_allowed:
        raise DryRunRejected(lint)

    run = _Run(request, run_id=uuid4().hex[:12])
    run.log(None, "run_started", f"Dry run of '{request.definition.name}' (trigger: {request.definition.trigger}).")

    reserved = {s.compensation_step for s in run.steps.values() if s.compensation_step}
    outcome: Literal["completed", "halted", "waiting_for_approval", "rejected"] = "completed"
    halted = False

    for step_id in lint.execution_order:
        step = run.steps[step_id]
        if step_id in reserved:
            continue
        inputs = run.inputs_for(step)
        if halted:
            run.record(step, "not_run", 0, inputs, None, "Run halted before this step.")
            continue

        blocking = [
            dep for dep in step.depends_on
            if dep in run.records and not (
                run.records[dep].status == "succeeded"
                or (run.records[dep].status == "failed" and run.steps[dep].on_failure == "continue")
            )
        ]
        if blocking:
            run.record(step, "blocked", 0, inputs, None, f"Waiting on {', '.join(blocking)}.")
            continue

        if step.kind == "approval":
            decision = request.approvals.get(step_id)
            if decision is None:
                run.record(step, "blocked", 0, inputs, None, "No approval decision recorded; downstream steps wait.")
                if outcome == "completed":
                    outcome = "waiting_for_approval"
            elif decision.decision == "rejected":
                run.record(step, "rejected", 0, inputs, None, f"Rejected by {decision.approver}.")
                outcome = "rejected"
            else:
                run.record(step, "succeeded", 0, inputs, {"approved_by": decision.approver}, f"Approved by {decision.approver}.")
            continue

        ok, attempts, output = run.call_stub(step, inputs)
        if ok:
            run.record(step, "succeeded", attempts, inputs, output, "Stub connector returned a placeholder output.")
            continue

        run.record(step, "failed", attempts, inputs, None, f"Failed after {attempts} attempt(s); on_failure={step.on_failure}.")
        if step.on_failure == "continue":
            continue
        if step.on_failure == "compensate" and step.compensation_step in run.steps:
            comp = run.steps[step.compensation_step]
            comp_ok, comp_attempts, comp_output = run.call_stub(comp, run.inputs_for(comp))
            run.record(comp, "compensated" if comp_ok else "failed", comp_attempts, run.inputs_for(comp), comp_output,
                       f"Compensation for {step_id} {'ran' if comp_ok else 'failed'}.")
        halted = True
        outcome = "halted"

    for comp_id in reserved - set(run.records):
        comp = run.steps[comp_id]
        run.record(comp, "skipped", 0, run.inputs_for(comp), None, "Compensation step; only runs when its step fails.")

    run.log(None, "run_finished", f"Outcome: {outcome}.")
    ordered = [run.records[sid] for sid in lint.execution_order if sid in run.records]
    return DryRunResult(
        run_id=run.run_id, name=request.definition.name, outcome=outcome, steps=ordered,
        would_be_external_calls=run.external, audit_log=run.audit, limitations=DRY_RUN_LIMITATIONS,
    )
