# Phase 1 workflow and simulation contract

## Allowlisted templates

The API exposes only three fixed template IDs:

| Workflow ID | Synthetic trigger | Required gates |
|---|---|---|
| `invoice_review` | Invoice reference and amount | Validate fields, compare amount with a bounded review threshold, require human review before payment |
| `employee_onboarding` | Employee reference, start date, and manager assignment | Validate required fields, check manager assignment, gate any access change on human approval |
| `data_sync_preview` | Synthetic schema status and row count | Validate schema, stop above 250 rows, require approval before any destination write |

Each template has three fixed scenarios: a happy path, a policy exception, and an invalid event. The invoice threshold can be configured from $100 through $1,000,000. The optional handoff step creates only a planned effect in the simulation result.

## Trace statuses

- `passed`: the synthetic check passed.
- `approval_required`: a future consequential action must be reviewed by a person; this is not an approval.
- `planned`: the step describes a draft that would be prepared; it was not created or sent.
- `skipped`: a prior gate blocked the flow or the optional step was disabled.
- `blocked`: a required field, schema, or hard row limit failed.

Overall results are `simulated`, `approval_required`, or `blocked`. Every response sets `effects_executed` to `false` and states the synthetic data and execution limitations.

## Execution boundary

The request accepts only typed template/scenario IDs, a boolean for the optional draft step, and the bounded invoice threshold. It rejects extra request properties. It cannot carry workflow code, connector settings, destination addresses, credentials, or arbitrary step definitions. The API has no workflow runner, connector, shell, file-write, database, network, or persistence path.

This contract does not implement live approvals, authorization, retries, idempotency, compensation, audit retention, or production run controls.
