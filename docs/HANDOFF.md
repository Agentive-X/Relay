# Relay handoff and plan

Last updated: 2026-12-12

## Source of truth

Public page: https://www.agentivex.online/agents/relay. Relay is the Automations Agent: turns plain-language process descriptions into workflows that run 24/7 (invoicing, onboarding, data syncs, handoffs between teams and agents), and tests, monitors, and recovers them. Guardrails: dry-run before activation, least-privilege connectors, approval for financial/customer-impacting steps by default, idempotent audited execution.

## Plan

| # | Step | Status |
|---|---|---|
| 1 | Three fixed templates with a deterministic simulator. | Done (earlier PR) |
| 2 | **Workflow definition linter** (`POST /api/workflows/lint`): declarative schema (trigger, typed steps, dependencies, retry/failure policy, config); structural checks (duplicates, unknown deps, cycles, compensation refs) and policy checks (approval before financial/customer impact, idempotency keys on external effects, retries capped at 5, `secret://` references instead of inline credentials); returns dry-run execution order. | Done (PR feat/relay-workflow-lint) |
| 3 | Dry-run executor for linted definitions against connector stubs with recorded inputs/outputs and an audit log. | Done: `POST /api/workflows/dry-run` (lint must pass first) runs steps in order against stubs, applies approval decisions, simulated failures, retries, `on_failure` (stop / continue / compensate), and returns per-step inputs/outputs, would-be external calls by impact, and a sequenced audit log. UI: Dry run section in the lint panel. Runs are not persisted yet. |
| 4 | Plain-language → workflow definition drafting with a model; every draft goes through the linter and a human review. | Next (needs model provider approval) |
| 5 | Workflow engine choice (e.g. Temporal vs queue + DB), real connectors with OAuth, approvals inbox, monitoring and recovery. | Blocked on owner (engine, connectors, approval matrix) |

## Verification (2026-12-12)

- `python -m pytest services/api/tests`: 24 passed (adds 7 dry-run tests).
- `npm run build` in `apps/web` (includes typecheck): passed.
- Not verified: browser UI.

## Known gaps

- `impact` is self-declared per step; connector metadata should eventually set it so a definition cannot under-declare.
- The linter is not yet connected to the simulator (the simulator still uses fixed templates).

## Open decisions for the owner

1. Workflow engine and hosting.
2. Approval matrix (who approves which impact class) and run retention.
