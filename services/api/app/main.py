from fastapi import FastAPI

from .schemas import SimulationRequest, SimulationResponse, WorkflowTemplate
from .simulator import simulate_workflow
from .templates import WORKFLOW_TEMPLATES

app = FastAPI(
    title="Relay Local Workflow Simulator",
    version="0.1.0",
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
