import { useEffect, useState, type FormEvent } from "react";
import { WorkflowLintPanel } from "./WorkflowLintPanel";
import {
  getWorkflowTemplates,
  simulateWorkflow,
  type ScenarioId,
  type SimulationResponse,
  type WorkflowId,
  type WorkflowTemplate,
} from "./api";

const DEFAULT_THRESHOLD_DOLLARS = "5000";

function statusLabel(status: SimulationResponse["status"]): string {
  if (status === "approval_required") return "Human approval required";
  if (status === "blocked") return "Blocked by validation or policy";
  return "Simulation complete";
}

function stepStatusLabel(status: SimulationResponse["steps"][number]["status"]): string {
  return status.replaceAll("_", " ");
}

export function App() {
  const [templates, setTemplates] = useState<WorkflowTemplate[]>([]);
  const [selectedWorkflowId, setSelectedWorkflowId] = useState<WorkflowId | "">("");
  const [scenarioId, setScenarioId] = useState<ScenarioId>("happy_path");
  const [thresholdDollars, setThresholdDollars] = useState(DEFAULT_THRESHOLD_DOLLARS);
  const [includeOptionalStep, setIncludeOptionalStep] = useState(true);
  const [simulation, setSimulation] = useState<SimulationResponse | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    getWorkflowTemplates()
      .then((items) => {
        if (active) {
          setTemplates(items);
          setSelectedWorkflowId(items[0]?.workflow_id ?? "");
          setScenarioId(items[0]?.scenarios[0]?.scenario_id ?? "happy_path");
          setLoadError(null);
        }
      })
      .catch((cause: unknown) => {
        if (active) {
          setLoadError(
            cause instanceof Error ? cause.message : "Could not load workflow templates.",
          );
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const selectedTemplate = templates.find(
    (template) => template.workflow_id === selectedWorkflowId,
  );
  const selectedScenario = selectedTemplate?.scenarios.find(
    (scenario) => scenario.scenario_id === scenarioId,
  );

  function chooseWorkflow(value: string) {
    const template = templates.find((item) => item.workflow_id === value);
    if (!template) return;
    setSelectedWorkflowId(template.workflow_id);
    setScenarioId(template.scenarios[0].scenario_id);
    setSimulation(null);
    setError(null);
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedTemplate || !selectedScenario) return;
    setLoading(true);
    setSimulation(null);
    setError(null);
    try {
      const threshold = Math.round(Number(thresholdDollars) * 100);
      setSimulation(
        await simulateWorkflow({
          workflow_id: selectedTemplate.workflow_id,
          scenario_id: selectedScenario.scenario_id,
          include_optional_step: includeOptionalStep,
          invoice_approval_threshold_cents: threshold,
        }),
      );
    } catch (cause: unknown) {
      setError(cause instanceof Error ? cause.message : "Simulation request failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="page-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="Relay home">
          <span className="brand-mark" aria-hidden="true">R</span>
          <span>Relay</span>
        </a>
        <span className="environment-tag">LOCAL SIMULATOR</span>
      </header>

      <section className="intro">
        <p className="eyebrow">Design the flow. Test the edge cases.</p>
        <h1>Make a workflow draft.<br /><span>See the gates before anything runs.</span></h1>
        <p className="intro-copy">
          Configure a fixed template and run it against synthetic events. This phase
          previews decisions only; it has no connected apps or live actions.
        </p>
      </section>

      <div className="safety-banner" role="note">
        <strong>Nothing is executed.</strong>
        <span>Approvals, tasks, messages, payments, access changes, and sync writes are previews only.</span>
      </div>

      <div className="layout">
        <form className="designer-card" onSubmit={submit}>
          <div className="card-heading">
            <div>
              <p className="eyebrow">WORKFLOW DESIGNER</p>
              <h2>Configure a draft</h2>
            </div>
            <span className="draft-badge">UNSAVED DRAFT</span>
          </div>

          {loadError ? (
            <p className="error-text" role="alert">{loadError}</p>
          ) : (
            <>
              <label className="field-label" htmlFor="workflow">Workflow template</label>
              <select
                id="workflow"
                value={selectedWorkflowId}
                onChange={(event) => chooseWorkflow(event.currentTarget.value)}
                disabled={loading || templates.length === 0}
              >
                {templates.map((template) => (
                  <option key={template.workflow_id} value={template.workflow_id}>
                    {template.name}
                  </option>
                ))}
              </select>

              {selectedTemplate && (
                <>
                  <p className="template-description">{selectedTemplate.description}</p>
                  <div className="trigger-box">
                    <span>TRIGGER</span>
                    <p>{selectedTemplate.trigger_description}</p>
                  </div>

                  <label className="field-label" htmlFor="scenario">Synthetic test scenario</label>
                  <select
                    id="scenario"
                    value={scenarioId}
                    onChange={(event) => {
                      const nextScenario = selectedTemplate.scenarios.find(
                        (scenario) => scenario.scenario_id === event.currentTarget.value,
                      );
                      if (nextScenario) {
                        setScenarioId(nextScenario.scenario_id);
                        setSimulation(null);
                      }
                    }}
                    disabled={loading}
                  >
                    {selectedTemplate.scenarios.map((scenario) => (
                      <option key={scenario.scenario_id} value={scenario.scenario_id}>
                        {scenario.label}
                      </option>
                    ))}
                  </select>
                  {selectedScenario && (
                    <p className="help-text">{selectedScenario.description}</p>
                  )}

                  {selectedTemplate.workflow_id === "invoice_review" && (
                    <div className="threshold-field">
                      <label className="field-label" htmlFor="threshold">
                        Draft review threshold (USD)
                      </label>
                      <input
                        id="threshold"
                        type="number"
                        min="100"
                        max="1000000"
                        step="100"
                        required
                        value={thresholdDollars}
                        onChange={(event) => setThresholdDollars(event.currentTarget.value)}
                        disabled={loading}
                      />
                      <p className="help-text">
                        Above this amount, the simulation requires human review. No payment is made.
                      </p>
                    </div>
                  )}

                  <section className="steps-builder" aria-labelledby="steps-title">
                    <div className="steps-heading">
                      <h3 id="steps-title">Workflow steps</h3>
                      <span>{selectedTemplate.required_steps.length} required · 1 optional</span>
                    </div>
                    <ol>
                      {selectedTemplate.required_steps.map((step) => (
                        <li key={step.step_id}>
                          <span className="step-index" aria-hidden="true" />
                          <div>
                            <strong>{step.label}</strong>
                            <p>{step.description}</p>
                          </div>
                          <span className="required-tag">REQUIRED</span>
                        </li>
                      ))}
                    </ol>
                    <label className="optional-step">
                      <input
                        type="checkbox"
                        checked={includeOptionalStep}
                        onChange={(event) => setIncludeOptionalStep(event.currentTarget.checked)}
                        disabled={loading}
                      />
                      <span>
                        <strong>{selectedTemplate.optional_step.label}</strong>
                        <small>{selectedTemplate.optional_step.description}</small>
                      </span>
                    </label>
                  </section>

                  <button className="simulate-button" type="submit" disabled={loading}>
                    {loading ? "Simulating…" : "Run synthetic simulation"}
                  </button>
                </>
              )}
            </>
          )}
          {error && <p className="error-text" role="alert">{error}</p>}
        </form>

        <aside className="boundary-card">
          <p className="eyebrow">PHASE 1 BOUNDARY</p>
          <h2>Safe by construction</h2>
          <ul>
            <li>Only fixed template IDs and predefined scenarios are accepted.</li>
            <li>No model, custom code, shell command, or user-defined expression runs.</li>
            <li>No connector credentials, network calls, or persistent writes exist.</li>
            <li>Financial, access, and destination-write effects remain gated previews.</li>
          </ul>
          <div className="template-count">
            <strong>{templates.length || "—"}</strong>
            <span>synthetic workflow templates</span>
          </div>
        </aside>
      </div>

      {simulation && (
        <section className="simulation-card" aria-live="polite">
          <div className="result-heading">
            <div>
              <p className="eyebrow">SIMULATION TRACE</p>
              <h2>{simulation.workflow_name}</h2>
              <p className="help-text">{simulation.scenario_label}</p>
            </div>
            <span className={`status-badge status-${simulation.status}`}>
              {statusLabel(simulation.status)}
            </span>
          </div>
          <div className="no-effects">
            Effects executed: <strong>{simulation.effects_executed ? "Yes" : "No"}</strong>
          </div>
          <div className="trace-grid">
            <section>
              <h3>Synthetic event</h3>
              <ul className="event-list">
                {simulation.event_summary.map((item) => <li key={item}>{item}</li>)}
              </ul>
            </section>
            <section>
              <h3>Step-by-step result</h3>
              <ol className="trace-list">
                {simulation.steps.map((step) => (
                  <li key={step.step_id}>
                    <div className="trace-step-title">
                      <strong>{step.label}</strong>
                      <span className={`step-status step-${step.status}`}>
                        {stepStatusLabel(step.status)}
                      </span>
                    </div>
                    <p>{step.detail}</p>
                  </li>
                ))}
              </ol>
            </section>
          </div>
          <section className="planned-effects">
            <h3>Planned effects (not executed)</h3>
            {simulation.planned_effects.length > 0 ? (
              <ul>
                {simulation.planned_effects.map((effect) => <li key={effect}>{effect}</li>)}
              </ul>
            ) : (
              <p>No effects were planned for this blocked or disabled path.</p>
            )}
          </section>
          <details className="limitations">
            <summary>Simulation limitations</summary>
            <ul>
              {simulation.limitations.map((limitation) => <li key={limitation}>{limitation}</li>)}
            </ul>
          </details>
          <p className="result-meta">
            Simulation {simulation.simulation_id} · {new Date(simulation.simulated_at).toLocaleString()}
          </p>
        </section>
      )}

      <footer>
        <span>Relay Phase 1 · Local synthetic workflow simulator</span>
        <span>Preview output is not authorization to run a real workflow.</span>
      </footer>
      <WorkflowLintPanel />
    </main>
  );
}
