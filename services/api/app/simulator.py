from datetime import UTC, datetime
from uuid import uuid4

from .schemas import (
    SimulationRequest,
    SimulationResponse,
    SimulationStatus,
    SimulationStep,
    StepStatus,
)
from .templates import TEMPLATE_BY_ID

LIMITATIONS = [
    "This simulator accepts only fixed workflow templates and synthetic scenarios.",
    "No connector, network service, command, file, or database is accessed.",
    "No workflow, task, message, account, invoice, payment, or destination record is created.",
    "Approval states and planned effects are previews; nothing is executed or persisted.",
    "This is not a production workflow engine or an authorization decision.",
]


def _step(
    step_id: str,
    label: str,
    status: StepStatus,
    detail: str,
) -> SimulationStep:
    return SimulationStep(
        step_id=step_id,
        label=label,
        status=status,
        detail=detail,
    )


def _optional_step(request: SimulationRequest, label: str, blocked: bool) -> SimulationStep:
    if blocked:
        status = "skipped"
        detail = "Skipped because a required input validation step was blocked."
    elif request.include_optional_step:
        status = "planned"
        detail = "Would prepare this draft; it is not sent or saved."
    else:
        status = "skipped"
        detail = "This optional step is disabled in the current draft."
    return _step("prepare_handoff", label, status, detail)


def _simulate_invoice(
    request: SimulationRequest,
) -> tuple[list[str], list[SimulationStep], list[str], SimulationStatus]:
    if request.scenario_id == "happy_path":
        reference = "INV-DEMO-001"
        amount_cents = 125_000
    elif request.scenario_id == "policy_exception":
        reference = "INV-DEMO-002"
        amount_cents = 750_000
    else:
        reference = ""
        amount_cents = 125_000

    event_summary = [
        f"Synthetic invoice reference: {reference or 'missing'}",
        f"Synthetic invoice amount: ${amount_cents / 100:,.2f}",
    ]
    blocked = not reference or amount_cents < 0
    steps = [
        _step(
            "validate_invoice",
            "Validate invoice fields",
            "blocked" if blocked else "passed",
            "A reference and non-negative amount are required."
            if blocked
            else "Reference and amount are present.",
        )
    ]
    planned_effects: list[str] = []
    approval_required = False

    if blocked:
        steps.extend(
            [
                _step(
                    "check_threshold",
                    "Check the configured review threshold",
                    "skipped",
                    "Skipped because invoice validation failed.",
                ),
                _step(
                    "approval_gate",
                    "Require human review before payment",
                    "skipped",
                    "Skipped because invoice validation failed.",
                ),
            ]
        )
    else:
        steps.append(
            _step(
                "check_threshold",
                "Check the configured review threshold",
                "passed",
                (
                    f"Amount is compared with the configured "
                    f"${request.invoice_approval_threshold_cents / 100:,.2f} threshold."
                ),
            )
        )
        approval_required = amount_cents > request.invoice_approval_threshold_cents
        steps.append(
            _step(
                "approval_gate",
                "Require human review before payment",
                "approval_required" if approval_required else "passed",
                "A human review is required; no payment is authorized or made."
                if approval_required
                else "Below the draft threshold; this simulator still makes no payment.",
            )
        )
        if approval_required:
            planned_effects.append(
                "Would pause for a human reviewer before any payment; not executed."
            )

    steps.append(
        _optional_step(
            request,
            "Prepare a finance handoff draft",
            blocked,
        )
    )
    if request.include_optional_step and not blocked:
        planned_effects.append("Would prepare a finance review handoff; not sent or saved.")

    status: SimulationStatus = (
        "blocked" if blocked else "approval_required" if approval_required else "simulated"
    )
    return event_summary, steps, planned_effects, status


def _simulate_onboarding(
    request: SimulationRequest,
) -> tuple[list[str], list[SimulationStep], list[str], SimulationStatus]:
    has_start_date = request.scenario_id != "invalid_event"
    has_manager = request.scenario_id != "policy_exception"
    event_summary = [
        "Synthetic employee reference: EMP-DEMO-001",
        f"Start date present: {'yes' if has_start_date else 'no'}",
        f"Manager assigned: {'yes' if has_manager else 'no'}",
    ]
    blocked = not has_start_date
    steps = [
        _step(
            "validate_employee",
            "Validate the new-hire event",
            "blocked" if blocked else "passed",
            "Employee reference and start date are required."
            if blocked
            else "Employee reference and start date are present.",
        )
    ]
    approval_required = False

    if blocked:
        steps.extend(
            [
                _step(
                    "check_manager",
                    "Check manager assignment",
                    "skipped",
                    "Skipped because the event is invalid.",
                ),
                _step(
                    "access_approval_gate",
                    "Gate access changes on human approval",
                    "skipped",
                    "Skipped because the event is invalid.",
                ),
            ]
        )
    else:
        manager_status = "passed" if has_manager else "approval_required"
        manager_detail = (
            "Manager is assigned."
            if has_manager
            else "No manager is assigned; a human must resolve the exception."
        )
        steps.append(
            _step("check_manager", "Check manager assignment", manager_status, manager_detail)
        )
        steps.append(
            _step(
                "access_approval_gate",
                "Gate access changes on human approval",
                "approval_required",
                "Any future access change requires explicit human approval; none is created.",
            )
        )
        approval_required = True

    steps.append(
        _optional_step(
            request,
            "Prepare an onboarding handoff draft",
            blocked,
        )
    )
    planned_effects = (
        ["Would prepare an onboarding checklist draft; not created or saved."]
        if request.include_optional_step and not blocked
        else []
    )
    status: SimulationStatus = (
        "blocked" if blocked else "approval_required" if approval_required else "simulated"
    )
    return event_summary, steps, planned_effects, status


def _simulate_sync(
    request: SimulationRequest,
) -> tuple[list[str], list[SimulationStep], list[str], SimulationStatus]:
    if request.scenario_id == "happy_path":
        row_count = 120
        schema_valid = True
    elif request.scenario_id == "policy_exception":
        row_count = 600
        schema_valid = True
    else:
        row_count = 120
        schema_valid = False

    event_summary = [
        f"Synthetic source rows: {row_count}",
        f"Expected schema present: {'yes' if schema_valid else 'no'}",
        "Preview limit: 250 rows",
    ]
    blocked = not schema_valid or row_count > 250
    row_limit_status: StepStatus = (
        "skipped" if not schema_valid else "blocked" if row_count > 250 else "passed"
    )
    row_limit_detail = (
        "Skipped because source schema validation failed."
        if not schema_valid
        else "The event exceeds the hard limit of 250 rows."
        if row_count > 250
        else "The event is within the 250-row preview limit."
    )
    steps = [
        _step(
            "validate_schema",
            "Validate the source schema",
            "blocked" if not schema_valid else "passed",
            "Unexpected fields were detected; the preview is stopped."
            if not schema_valid
            else "The expected synthetic fields are present.",
        ),
        _step(
            "check_row_limit",
            "Check the preview row limit",
            row_limit_status,
            row_limit_detail,
        ),
    ]
    if blocked:
        steps.append(
            _step(
                "destination_approval_gate",
                "Require approval before destination writes",
                "skipped",
                "Skipped because source validation or the row limit failed.",
            )
        )
    else:
        steps.append(
            _step(
                "destination_approval_gate",
                "Require approval before destination writes",
                "approval_required",
                "A human must approve any future destination write; none is performed.",
            )
        )
    steps.append(
        _optional_step(
            request,
            "Prepare a sync review summary",
            blocked,
        )
    )
    planned_effects = (
        ["Would prepare a bounded sync preview; no destination records are written."]
        if request.include_optional_step and not blocked
        else []
    )
    status: SimulationStatus = "blocked" if blocked else "approval_required"
    return event_summary, steps, planned_effects, status


def simulate_workflow(request: SimulationRequest) -> SimulationResponse:
    template = TEMPLATE_BY_ID[request.workflow_id]
    if request.workflow_id == "invoice_review":
        event_summary, steps, planned_effects, status = _simulate_invoice(request)
    elif request.workflow_id == "employee_onboarding":
        event_summary, steps, planned_effects, status = _simulate_onboarding(request)
    else:
        event_summary, steps, planned_effects, status = _simulate_sync(request)

    return SimulationResponse(
        simulation_id=uuid4(),
        simulated_at=datetime.now(UTC),
        workflow_id=request.workflow_id,
        workflow_name=template.name,
        scenario_id=request.scenario_id,
        scenario_label=next(
            scenario.label
            for scenario in template.scenarios
            if scenario.scenario_id == request.scenario_id
        ),
        status=status,
        event_summary=event_summary,
        steps=steps,
        planned_effects=planned_effects,
        effects_executed=False,
        limitations=LIMITATIONS,
    )
