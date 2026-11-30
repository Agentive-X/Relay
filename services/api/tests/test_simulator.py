import pytest

from services.api.app.schemas import SimulationRequest
from services.api.app.simulator import simulate_workflow
from services.api.app.templates import WORKFLOW_TEMPLATES


def test_catalog_contains_only_fixed_templates() -> None:
    assert [template.workflow_id for template in WORKFLOW_TEMPLATES] == [
        "invoice_review",
        "employee_onboarding",
        "data_sync_preview",
    ]
    assert all(template.optional_step.step_id == "prepare_handoff" for template in WORKFLOW_TEMPLATES)


def test_invoice_below_threshold_only_plans_a_draft() -> None:
    result = simulate_workflow(
        SimulationRequest(workflow_id="invoice_review", scenario_id="happy_path")
    )

    assert result.status == "simulated"
    assert result.effects_executed is False
    assert all("not" in effect for effect in result.planned_effects)
    assert any(step.step_id == "approval_gate" and step.status == "passed" for step in result.steps)
    assert any(step.status == "planned" for step in result.steps)


def test_invoice_above_threshold_requires_review_and_never_pays() -> None:
    result = simulate_workflow(
        SimulationRequest(
            workflow_id="invoice_review",
            scenario_id="policy_exception",
            invoice_approval_threshold_cents=500_000,
        )
    )

    assert result.status == "approval_required"
    assert result.effects_executed is False
    assert "human reviewer" in " ".join(result.planned_effects)
    assert "payment" in " ".join(result.limitations)


def test_threshold_is_configurable_and_bounded() -> None:
    result = simulate_workflow(
        SimulationRequest(
            workflow_id="invoice_review",
            scenario_id="happy_path",
            invoice_approval_threshold_cents=100_000,
            include_optional_step=False,
        )
    )

    assert result.status == "approval_required"
    assert all(step.status != "planned" for step in result.steps)

    with pytest.raises(ValueError):
        SimulationRequest(
            workflow_id="invoice_review",
            invoice_approval_threshold_cents=1,
        )


def test_invalid_invoice_is_blocked_before_optional_step() -> None:
    result = simulate_workflow(
        SimulationRequest(
            workflow_id="invoice_review",
            scenario_id="invalid_event",
        )
    )

    assert result.status == "blocked"
    assert result.planned_effects == []
    assert result.steps[0].status == "blocked"
    assert all(step.status == "skipped" for step in result.steps[1:])


def test_onboarding_access_requires_human_approval() -> None:
    result = simulate_workflow(
        SimulationRequest(
            workflow_id="employee_onboarding",
            scenario_id="happy_path",
        )
    )

    assert result.status == "approval_required"
    assert any(step.step_id == "access_approval_gate" and step.status == "approval_required" for step in result.steps)
    assert result.effects_executed is False


@pytest.mark.parametrize(
    ("scenario_id", "expected_status"),
    [
        ("happy_path", "approval_required"),
        ("policy_exception", "blocked"),
        ("invalid_event", "blocked"),
    ],
)
def test_data_sync_never_writes_and_blocks_unsafe_input(
    scenario_id: str,
    expected_status: str,
) -> None:
    result = simulate_workflow(
        SimulationRequest(
            workflow_id="data_sync_preview",
            scenario_id=scenario_id,
        )
    )

    assert result.status == expected_status
    assert result.effects_executed is False
    if scenario_id == "invalid_event":
        assert result.steps[1].status == "skipped"
    assert all("not" in effect or "no" in effect for effect in result.planned_effects)
