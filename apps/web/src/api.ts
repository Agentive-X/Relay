export type WorkflowId =
  | "invoice_review"
  | "employee_onboarding"
  | "data_sync_preview";

export type ScenarioId = "happy_path" | "policy_exception" | "invalid_event";

export type StepOption = {
  step_id: string;
  label: string;
  description: string;
};

export type ScenarioOption = {
  scenario_id: ScenarioId;
  label: string;
  description: string;
};

export type WorkflowTemplate = {
  workflow_id: WorkflowId;
  name: string;
  description: string;
  trigger_description: string;
  required_steps: StepOption[];
  optional_step: StepOption;
  scenarios: ScenarioOption[];
};

export type SimulationRequest = {
  workflow_id: WorkflowId;
  scenario_id: ScenarioId;
  include_optional_step: boolean;
  invoice_approval_threshold_cents: number;
};

export type SimulationStep = {
  step_id: string;
  label: string;
  status: "passed" | "approval_required" | "planned" | "skipped" | "blocked";
  detail: string;
};

export type SimulationResponse = {
  simulation_id: string;
  simulated_at: string;
  workflow_id: WorkflowId;
  workflow_name: string;
  scenario_id: ScenarioId;
  scenario_label: string;
  status: "simulated" | "approval_required" | "blocked";
  event_summary: string[];
  steps: SimulationStep[];
  planned_effects: string[];
  effects_executed: false;
  limitations: string[];
};

type ErrorDetail = {
  detail?: unknown;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function getErrorMessage(payload: unknown, status: number): string {
  if (isRecord(payload)) {
    const body = payload as ErrorDetail;
    if (typeof body.detail === "string") {
      return body.detail;
    }
    if (Array.isArray(body.detail)) {
      return body.detail
        .map((item) => (isRecord(item) && typeof item.msg === "string" ? `${(item.loc as unknown[] | undefined)?.slice(1).join(".") ?? ""}: ${item.msg}` : "Invalid definition."))
        .join(" ");
    }
  }
  return `Relay request failed with HTTP ${status}.`;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });
  const payload: unknown = await response.json();
  if (!response.ok) {
    throw new Error(getErrorMessage(payload, response.status));
  }
  return payload as T;
}

export function getWorkflowTemplates(): Promise<WorkflowTemplate[]> {
  return requestJson<WorkflowTemplate[]>("/api/templates");
}

export function simulateWorkflow(
  request: SimulationRequest,
): Promise<SimulationResponse> {
  return requestJson<SimulationResponse>("/api/simulate", {
    method: "POST",
    body: JSON.stringify(request),
  });
}

export type LintFinding = { severity: "error" | "warning"; step_id: string | null; rule: string; message: string };
export type LintResult = {
  name: string;
  dry_run_allowed: boolean;
  execution_order: string[];
  approval_gates: string[];
  findings: LintFinding[];
  limitations: string[];
};

export type DryRunStep = {
  step_id: string;
  kind: string;
  connector: string | null;
  status: "succeeded" | "failed" | "skipped" | "blocked" | "rejected" | "compensated" | "not_run";
  attempts: number;
  note: string;
};
export type DryRunResult = {
  run_id: string;
  outcome: "completed" | "halted" | "waiting_for_approval" | "rejected";
  steps: DryRunStep[];
  would_be_external_calls: Record<"internal" | "customer" | "financial", number>;
  audit_log: { seq: number; step_id: string | null; event: string; detail: string }[];
  limitations: string[];
};
export type ApprovalDecision = { approver: string; decision: "approved" | "rejected" };

export function dryRunWorkflow(
  definition: unknown,
  approvals: Record<string, ApprovalDecision>,
  stubFailures: Record<string, number>,
): Promise<DryRunResult> {
  return requestJson<DryRunResult>("/api/workflows/dry-run", {
    method: "POST",
    body: JSON.stringify({ definition, approvals, stub_failures: stubFailures }),
  });
}

export function lintWorkflow(definition: unknown): Promise<LintResult> {
  return requestJson<LintResult>("/api/workflows/lint", { method: "POST", body: JSON.stringify(definition) });
}
