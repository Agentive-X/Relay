"""Static validation and policy linting for declarative workflow definitions.

Nothing is executed. The result says whether a definition would be allowed
to proceed to a dry run, lists every finding, and gives the execution order.
"""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

StepKind = Literal["read", "transform", "write", "notify", "approval", "payment"]
Impact = Literal["internal", "customer", "financial"]
Severity = Literal["error", "warning"]

MAX_RETRIES = 5
SECRET_KEY_PATTERN = re.compile(r"(password|secret|token|api[_-]?key|credential)", re.IGNORECASE)
STEP_ID_PATTERN = r"^[a-z][a-z0-9_]{1,39}$"


class RetryPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_attempts: int = Field(default=1, ge=1, le=20)
    backoff_seconds: int = Field(default=30, ge=0, le=3600)


class WorkflowStep(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step_id: str = Field(pattern=STEP_ID_PATTERN)
    kind: StepKind
    connector: str | None = Field(default=None, max_length=60)
    impact: Impact = "internal"
    depends_on: list[str] = Field(default=[], max_length=20)
    idempotency_key: str | None = Field(default=None, max_length=200)
    retry: RetryPolicy = RetryPolicy()
    on_failure: Literal["stop", "compensate", "continue"] = "stop"
    compensation_step: str | None = None
    config: dict[str, str | int | float | bool] = Field(default={}, max_length=30)


class WorkflowDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=3, max_length=120)
    trigger: Literal["manual", "schedule", "webhook", "record_created", "record_updated"]
    steps: list[WorkflowStep] = Field(min_length=1, max_length=50)


class LintFinding(BaseModel):
    severity: Severity
    step_id: str | None
    rule: str
    message: str


class LintResult(BaseModel):
    name: str
    dry_run_allowed: bool
    execution_order: list[str]
    approval_gates: list[str]
    findings: list[LintFinding]
    limitations: list[str]


LINT_LIMITATIONS = [
    "Static checks only: no connector was called and no step was executed.",
    "A clean result allows a dry run; activation still needs a named owner's approval.",
]


def _order(steps: dict[str, WorkflowStep]) -> tuple[list[str], set[str]]:
    """Kahn topological sort; returns order and the ids left in cycles."""
    remaining = {sid: {d for d in s.depends_on if d in steps} for sid, s in steps.items()}
    order: list[str] = []
    ready = sorted(sid for sid, deps in remaining.items() if not deps)
    while ready:
        current = ready.pop(0)
        order.append(current)
        del remaining[current]
        for sid, deps in remaining.items():
            deps.discard(current)
        ready = sorted(set(ready) | {sid for sid, deps in remaining.items() if not deps})
    return order, set(remaining)


def _ancestors(step_id: str, steps: dict[str, WorkflowStep]) -> set[str]:
    seen: set[str] = set()
    stack = list(steps[step_id].depends_on)
    while stack:
        current = stack.pop()
        if current in seen or current not in steps:
            continue
        seen.add(current)
        stack.extend(steps[current].depends_on)
    return seen


def lint_workflow(definition: WorkflowDefinition) -> LintResult:
    findings: list[LintFinding] = []

    def add(severity: Severity, step: str | None, rule: str, message: str) -> None:
        findings.append(LintFinding(severity=severity, step_id=step, rule=rule, message=message))

    steps: dict[str, WorkflowStep] = {}
    for step in definition.steps:
        if step.step_id in steps:
            add("error", step.step_id, "duplicate-step", "Step ids must be unique.")
        steps[step.step_id] = step

    for step in steps.values():
        for dep in step.depends_on:
            if dep not in steps:
                add("error", step.step_id, "unknown-dependency", f"Depends on '{dep}', which is not defined.")
        if step.kind in {"read", "write", "notify", "payment"} and not step.connector:
            add("error", step.step_id, "missing-connector", f"A {step.kind} step must name its connector.")
        external_effect = step.kind in {"write", "notify", "payment"}
        if external_effect and not step.idempotency_key:
            add("error", step.step_id, "missing-idempotency-key",
                "Steps with external effects need an idempotency key so retries cannot duplicate work.")
        if step.retry.max_attempts > MAX_RETRIES:
            add("error", step.step_id, "unbounded-retry", f"Retries are capped at {MAX_RETRIES} attempts.")
        if step.kind == "payment" or step.impact in {"customer", "financial"}:
            gated = any(steps[a].kind == "approval" for a in _ancestors(step.step_id, steps) if a in steps)
            if not gated and step.kind != "approval":
                add("error", step.step_id, "missing-approval",
                    "Financial or customer-impacting steps need an approval step before them.")
        if step.on_failure == "compensate":
            if not step.compensation_step:
                add("error", step.step_id, "missing-compensation", "on_failure=compensate needs a compensation_step.")
            elif step.compensation_step not in steps:
                add("error", step.step_id, "unknown-compensation", f"Compensation step '{step.compensation_step}' is not defined.")
        if external_effect and step.on_failure == "continue":
            add("warning", step.step_id, "continue-after-external-failure",
                "Continuing after a failed external effect can leave systems inconsistent.")
        for key, value in step.config.items():
            if SECRET_KEY_PATTERN.search(key) and isinstance(value, str) and not value.startswith("secret://"):
                add("error", step.step_id, "inline-secret",
                    f"Config '{key}' looks like a credential; reference it as secret://name instead.")

    order, cyclic = _order(steps)
    for step_id in sorted(cyclic):
        add("error", step_id, "dependency-cycle", "This step is part of a dependency cycle.")

    if definition.trigger in {"webhook", "record_created", "record_updated"} and not any(
        s.kind in {"write", "payment"} and s.idempotency_key for s in steps.values()
    ) and any(s.kind in {"write", "payment"} for s in steps.values()):
        add("warning", None, "event-trigger-replay", "Event triggers can be delivered more than once; make writes idempotent.")

    return LintResult(
        name=definition.name,
        dry_run_allowed=not any(f.severity == "error" for f in findings),
        execution_order=order if not cyclic else [],
        approval_gates=[s.step_id for s in definition.steps if s.kind == "approval"],
        findings=findings,
        limitations=LINT_LIMITATIONS,
    )
