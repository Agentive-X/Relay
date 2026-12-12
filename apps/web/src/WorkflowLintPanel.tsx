import { useState } from "react";
import { dryRunWorkflow, lintWorkflow, type ApprovalDecision, type DryRunResult, type LintResult } from "./api";

const OUTCOME_LABEL: Record<DryRunResult["outcome"], string> = {
  completed: "Completed",
  halted: "Halted after a failure",
  waiting_for_approval: "Waiting for approval",
  rejected: "Stopped: approval rejected",
};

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
  const [approved, setApproved] = useState<Record<string, boolean>>({});
  const [failStep, setFailStep] = useState("");
  const [dryRun, setDryRun] = useState<DryRunResult | null>(null);

  const parse = (): unknown => {
    try {
      return JSON.parse(source);
    } catch {
      setError("The definition is not valid JSON.");
      return undefined;
    }
  };

  const runDry = async () => {
    setError(null);
    setDryRun(null);
    const definition = parse();
    if (definition === undefined || !result) return;
    const approvals: Record<string, ApprovalDecision> = {};
    for (const gate of result.approval_gates) {
      approvals[gate] = { approver: "Dry-run reviewer", decision: approved[gate] ? "approved" : "rejected" };
    }
    try {
      setDryRun(await dryRunWorkflow(definition, approvals, failStep ? { [failStep]: 99 } : {}));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The dry run could not be started.");
    }
  };

  const run = async () => {
    setError(null);
    setResult(null);
    setDryRun(null);
    const definition = parse();
    if (definition === undefined) return;
    try {
      const lint = await lintWorkflow(definition);
      setResult(lint);
      setApproved(Object.fromEntries(lint.approval_gates.map((gate) => [gate, true])));
      setFailStep("");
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
          {result.dry_run_allowed && (
            <fieldset>
              <legend>Dry run with stub connectors</legend>
              {result.approval_gates.map((gate) => (
                <label key={gate}>
                  <input
                    type="checkbox"
                    checked={approved[gate] ?? false}
                    onChange={(e) => setApproved({ ...approved, [gate]: e.target.checked })}
                  />{" "}
                  Approve {gate} (unchecked = rejected)
                </label>
              ))}
              <label htmlFor="fail-step">Simulate a failing step</label>
              <select id="fail-step" value={failStep} onChange={(e) => setFailStep(e.target.value)}>
                <option value="">None</option>
                {result.execution_order.map((id) => <option key={id} value={id}>{id}</option>)}
              </select>
              <button type="button" onClick={() => void runDry()}>Dry run</button>
            </fieldset>
          )}
        </div>
      )}
      {dryRun && (
        <div aria-live="polite">
          <p><strong>{OUTCOME_LABEL[dryRun.outcome]}</strong> · run {dryRun.run_id}</p>
          <p>
            Would-be external calls: {dryRun.would_be_external_calls.financial} financial,{" "}
            {dryRun.would_be_external_calls.customer} customer, {dryRun.would_be_external_calls.internal} internal.
          </p>
          <ol>
            {dryRun.steps.map((s) => (
              <li key={s.step_id}>
                <strong>{s.step_id}</strong> ({s.kind}{s.connector ? ` via ${s.connector}` : ""}): {s.status.replace("_", " ")}
                {s.attempts > 1 ? `, ${s.attempts} attempts` : ""}. {s.note}
              </li>
            ))}
          </ol>
          <details>
            <summary>Audit log ({dryRun.audit_log.length} events)</summary>
            <ol>{dryRun.audit_log.map((e) => <li key={e.seq}>{e.step_id ? `[${e.step_id}] ` : ""}{e.event}: {e.detail}</li>)}</ol>
          </details>
          <ul>{dryRun.limitations.map((item) => <li key={item}>{item}</li>)}</ul>
        </div>
      )}
    </section>
  );
}
