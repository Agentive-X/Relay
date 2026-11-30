# Relay architecture

## Status

Target architecture brief, not an implementation or compliance assertion. Keep this document synchronized with the actual deployment and approved product scope.

## Current repository evidence

The local MVP contains a React/Vite/TypeScript UI and FastAPI API. The API exposes a fixed template catalog and deterministically simulates synthetic events. All template logic is local code; no workflow engine, model, connector, network service, or persistence is used.

## Phase 1 simulation flow

1. The browser loads the allowlisted workflow templates and their predefined scenarios.
2. The operator selects a template and synthetic scenario, sets a bounded invoice threshold if relevant, and optionally includes a draft handoff step.
3. The API validates the typed request and applies only the selected fixed workflow function.
4. The response returns a step trace, approval gates, planned effects, and `effects_executed: false`.

The request cannot provide executable code, connector names, destinations, or arbitrary step definitions. The simulator creates no files, database records, tasks, messages, invoices, accounts, or sync writes.

See the [workflow contract](workflow-contract.md) for template IDs, scenarios, trace statuses, and the execution boundary.

## Target service boundary

This product owns its domain workflow, API/UI, data model, evaluations, and product-specific integrations. Shared identity, authorization, model access, approvals, audit, and handoff capabilities are proposed platform contracts; no runtime dependency is assumed until it is implemented, versioned, and reviewed.

## Request flow

1. Authenticate and resolve workspace, role, product entitlement, and current policy.
2. Validate and classify the request; retrieve only tenant-authorized evidence.
3. Execute a versioned workflow using allowlisted models and tools; treat user documents and connector output as untrusted.
4. Validate the output and preserve required evidence/provenance.
5. Pause for approval before consequential external effects; reauthorize at execution time.
6. Record actor, workspace, workflow/policy/model versions, approval, outcome, and correlation ID with sensitive payloads minimized.

## Product-specific data and controls

Customer, employee, billing, and workflow execution records plus connector credentials. Keep secrets outside workflow definitions and model context; tenant-scope every run and artifact.

Phase 1 uses fixed synthetic event fields only; no customer, employee, or billing data is accepted or stored.

## Dependencies and failure behavior

Use explicit timeouts, bounded retries, idempotency for external actions, and visible escalation for unrecoverable failures. Model/provider outages must not silently produce success-shaped responses. Define degraded behavior and rollback before enabling a live integration.

## Not yet specified

Workflow-engine selection, connector model and scopes, live authorization and approval enforcement, retry/idempotency and compensation, run retention, cloud topology, shared runtime contracts, data residency/retention, SLOs, and operational owners remain open until approved in the organization architecture and product decisions.
