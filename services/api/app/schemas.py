from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

WorkflowId = Literal[
    "invoice_review",
    "employee_onboarding",
    "data_sync_preview",
]
ScenarioId = Literal["happy_path", "policy_exception", "invalid_event"]
StepStatus = Literal["passed", "approval_required", "planned", "skipped", "blocked"]
SimulationStatus = Literal["simulated", "approval_required", "blocked"]


class StepOption(BaseModel):
    step_id: str
    label: str
    description: str


class ScenarioOption(BaseModel):
    scenario_id: ScenarioId
    label: str
    description: str


class WorkflowTemplate(BaseModel):
    workflow_id: WorkflowId
    name: str
    description: str
    trigger_description: str
    required_steps: list[StepOption]
    optional_step: StepOption
    scenarios: list[ScenarioOption]


class SimulationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    workflow_id: WorkflowId
    scenario_id: ScenarioId = "happy_path"
    include_optional_step: bool = True
    invoice_approval_threshold_cents: int = Field(
        default=500_000,
        ge=10_000,
        le=100_000_000,
    )


class SimulationStep(BaseModel):
    step_id: str
    label: str
    status: StepStatus
    detail: str


class SimulationResponse(BaseModel):
    simulation_id: UUID
    simulated_at: datetime
    workflow_id: WorkflowId
    workflow_name: str
    scenario_id: ScenarioId
    scenario_label: str
    status: SimulationStatus
    event_summary: list[str]
    steps: list[SimulationStep]
    planned_effects: list[str]
    effects_executed: Literal[False]
    limitations: list[str]
