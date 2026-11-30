# Relay architecture

## Status

Target architecture brief, not an implementation or compliance assertion. Keep this document synchronized with the actual deployment and approved product scope.

## Current repository evidence

The repository README describes a product starter and states that application source code is not included.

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

## Dependencies and failure behavior

Use explicit timeouts, bounded retries, idempotency for external actions, and visible escalation for unrecoverable failures. Model/provider outages must not silently produce success-shaped responses. Define degraded behavior and rollback before enabling a live integration.

## Not yet specified

Cloud topology, shared runtime contracts, data residency/retention, SLOs, and operational owners remain open until approved in the organization architecture and product decisions.
