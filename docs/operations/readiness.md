# Operations readiness

## Current status

The repository includes a local template designer and synthetic simulator only. Production readiness is not established; no workflow engine, connectors, identity, persistence, or deployment is configured.

## Local MVP

- Start the API bound to loopback on port 8002 and the Vite UI on port 5175.
- The UI proxies `/api` to the local API; no public service or external provider is contacted.
- The simulator evaluates only three fixed templates against built-in synthetic scenarios.
- Every result is a preview; no external effects occur, even when a step is marked planned or approval-required.
- The invoice threshold is bounded; invalid schema, required fields, and oversized sync previews stop at explicit gates.

## Before any production launch

- Assign service, security, privacy, and domain owners; approve data flows and retention/deletion.
- Document environments, configuration names, secret sources, deployment steps, and access boundaries.
- Define SLOs, health/readiness checks, dashboards, alerts, support escalation, and cost limits.
- Exercise backup restoration, incident response, credential revocation, rollback, and provider outage behavior.
- Validate accessibility and user-visible escalation/approval flows.
- Complete product-specific safety, security, and domain acceptance in a non-production environment.
- Confirm production external actions are disabled until required approvals and guardrails are proven.

## Runbook links

No product runbook exists yet; simulation, retry/recovery, kill-switch, and incident procedures are phase gates.

## Release status

Do not infer production readiness from a successful build, a marketing page, or a passing local test. Record evidence, reviewers, known limitations, and rollback criteria for each release.
