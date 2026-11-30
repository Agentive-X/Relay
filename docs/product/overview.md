# Relay product overview

## Status and source

This working product brief is based on the public product page reviewed on 2026-11-30. It describes intended behavior, not proof of implementation or production readiness. See https://www.agentivex.online/agents/relay.

## Users and outcome

Workflow automation assistant that turns described business processes into tested, monitored workflows for invoicing, onboarding, data syncs, and team handoffs.

## Primary workflows

- Convert a process into a typed workflow with triggers, conditions, and exception paths.
- Validate and dry-run against synthetic/test data before activation.
- Run with scoped connector permissions, bounded retries, run history, and human escalation.

## Guardrails and non-goals

- Test before activation; live execution requires an authorized operator.
- Require approval by default for money movement, customer communications, access changes, and other consequential effects.
- Enforce idempotency, replay safety, per-step permissions, and complete run-level audit.

## Acceptance conditions

- The user can review inputs, evidence, output, and uncertainty before relying on consequential results.
- Every action is authorized for the current workspace and actor; cross-tenant access is denied and tested.
- External effects are disabled by default until the product owner approves a scoped policy and human-review path.
- Failures, incomplete data, and escalation are visible; retries do not duplicate irreversible work.
- Domain evaluation uses reviewed synthetic cases and named acceptance thresholds.

## Open product decisions

- Choose workflow engine and connector model only after current-stack and reliability review.
- Define approval matrix, retry/compensation behavior, run retention, and operator ownership.
