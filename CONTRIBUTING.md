# Contributing

## Workflow

1. Branch from the latest organization default branch; use a focused feature branch.
2. Keep each pull request limited to one coherent change.
3. Update product, architecture, security, and operations docs when the change affects them.
4. Run the checks documented by this repository and report exact results.
5. Push to your fork and open a pull request to the organization repository. Do not push directly to the default branch.

## Review expectations

- Include context, scope, verification, rollout, and rollback.
- Identify data sensitivity, tenant boundaries, AI safety, and external side effects.
- Use synthetic fixtures. Never commit secrets, production data, or sensitive customer identifiers.
- Do not claim a feature, security control, compliance status, or certification without reviewed evidence.
