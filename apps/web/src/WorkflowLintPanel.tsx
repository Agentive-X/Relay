import { useState } from "react";
import { lintWorkflow, type LintResult } from "./api";

const EXAMPLE = {
  name: "Invoice approval",
  trigger: "record_created",
  steps: [
    { step_id: "fetch_invoice", kind: "read", connector: "accounting" },
    { step_id: "manager_approval", kind: "approval", depends_on: ["fetch_invoice"] },
    {
      step_id: "pay_vendor",
      kind: "payment",
      connector: "bank",
      impact: "financial",
      depends_on: ["manager_approval"],
      idempotency_key: "invoice:{invoice_id}",
      retry: { max_attempts: 3 },
    },
  ],
};

export function WorkflowLintPanel() {
  const [source, setSource] = useState(JSON.stringify(EXAMPLE, null, 2));
  const [result, setResult] = useState<LintResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const run = async () => {
    setError(null);
    setResult(null);
    let definition: unknown;
    try {
      definition = JSON.parse(source);
    } catch {
      setError("The definition is not valid JSON.");
      return;
    }
    try {
      setResult(await lintWorkflow(definition));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The definition could not be checked.");
    }
  };

  return (
    <section className="lint-panel" aria-labelledby="lint-title">
      <h2 id="lint-title">Check a workflow definition</h2>
      <p>
        Relay checks structure and policy before any dry run: approvals before financial or customer-impacting
        steps, idempotency keys on external effects, bounded retries, and no inline credentials. Nothing runs.
      </p>
      <label htmlFor="workflow-json">Workflow definition (JSON)</label>
      <textarea id="workflow-json" rows={16} spellCheck={false} value={source} onChange={(e) => setSource(e.target.value)} />
      <button type="button" onClick={() => void run()}>Check definition</button>
      {error && <p role="alert">{error}</p>}
      {result && (
        <div aria-live="polite">
          <p><strong>{result.dry_run_allowed ? "Ready for a dry run." : "Fix the errors below before a dry run."}</strong></p>
          {result.execution_order.length > 0 && <p>Order: {result.execution_order.join(" → ")}</p>}
          {result.findings.length > 0 && (
            <ul>
              {result.findings.map((f, index) => (
                <li key={index} className={`lint-${f.severity}`}>
                  <strong>{f.severity.toUpperCase()}</strong> {f.step_id ? `[${f.step_id}] ` : ""}{f.message}
                </li>
              ))}
            </ul>
          )}
          <ul>{result.limitations.map((item) => <li key={item}>{item}</li>)}</ul>
        </div>
      )}
    </section>
  );
}
