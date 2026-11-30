# Operations readiness

## Current status

No application runtime, deployment, or operational controls are present in this starter repository; production readiness is not established.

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
