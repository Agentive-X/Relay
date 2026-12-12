from fastapi import FastAPI, HTTPException

from .dry_run import DryRunRejected, DryRunRequest, DryRunResult, dry_run

from .lint import LintResult, WorkflowDefinition, lint_workflow
from .schemas import SimulationRequest, SimulationResponse, WorkflowTemplate
from .simulator import simulate_workflow
from .templates import WORKFLOW_TEMPLATES

app = FastAPI(
    title="Relay Local Workflow Simulator",
    version="0.2.0",
    description="Local-only workflow templates and deterministic synthetic simulations.",
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/templates", response_model=list[WorkflowTemplate])
def get_templates() -> list[WorkflowTemplate]:
    return list(WORKFLOW_TEMPLATES)


@app.post("/api/simulate", response_model=SimulationResponse)
def simulate(request: SimulationRequest) -> SimulationResponse:
    return simulate_workflow(request)


@app.post("/api/workflows/lint", response_model=LintResult)
def lint(definition: WorkflowDefinition) -> LintResult:
    return lint_workflow(definition)


@app.post("/api/workflows/dry-run", response_model=DryRunResult)
def run_dry(request: DryRunRequest) -> DryRunResult:
    try:
        return dry_run(request)
    except DryRunRejected as exc:
        raise HTTPException(status_code=422, detail={"message": str(exc), "lint": exc.lint.model_dump()}) from exc
