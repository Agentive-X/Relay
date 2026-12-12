# Relay

![Relay logo](https://www.agentivex.online/agent-logos/relay.png)

**Automations Agent by [AgentiveX](https://www.agentivex.online/)**

Relay is intended to turn business processes into tested, monitored workflows for invoicing, onboarding, data syncs, and team handoffs.

## Phase 1 local simulator

This repository currently provides a local workflow-template designer and deterministic simulator. Choose one of three fixed templates, select a synthetic scenario, configure a bounded invoice review threshold, and optionally include a handoff draft step.

- A workflow definition linter (`POST /api/workflows/lint`) checks declarative definitions for structure and policy and returns a dry-run order; see [docs/HANDOFF.md](docs/HANDOFF.md).
- No free-text-to-workflow model or arbitrary workflow code.
- No connector credentials, connected apps, external requests, or workflow engine.
- No tasks, messages, accounts, invoices, payments, or destination records are created.
- Planned actions and approval gates are previews; nothing is executed or persisted.
- This MVP is not production-ready and does not implement authorization, live approvals, retries, idempotency, or compensation.

## Project structure

```text
apps/
  web/                 React + Vite + TypeScript local designer
services/
  api/
    app/               FastAPI template catalog and safe simulator
    tests/             Simulation and API contract tests
docs/
  architecture/        System design and workflow contract
  operations/          Local operation and production-readiness gates
  product/             Product scope and phase boundaries
  security/            Security baseline and risk notes
```

## Local setup

Requirements: Python 3.11+ and Node.js 22+.

Create the project-local Python environment and install its pinned dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r services\api\requirements.txt
```

Install the web dependencies:

```powershell
Set-Location apps\web
npm ci
Set-Location ..\..
```

Run the API and web app in separate terminals from the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn services.api.app.main:app --host 127.0.0.1 --port 8002
```

```powershell
Set-Location apps\web
npm run dev
```

Open `http://127.0.0.1:5175`. The local Vite server proxies `/api` to the loopback API on port 8002.

## Checks

```powershell
.\.venv\Scripts\python.exe -m pytest services\api\tests
Set-Location apps\web
npm ci
npm run build
```

## Documentation

- [Product overview](docs/product/overview.md)
- [Architecture](docs/architecture/overview.md)
- [Workflow contract](docs/architecture/workflow-contract.md)
- [Security baseline](docs/security/baseline.md)
- [Operations readiness](docs/operations/readiness.md)
- [Contributing](CONTRIBUTING.md)
- [Security reporting](SECURITY.md)

## Support

For help, visit [saadmaz.com/contact](https://saadmaz.com/contact) or email [hello@saadmaz.com](mailto:hello@saadmaz.com).

## License

No license file is included at this time.
