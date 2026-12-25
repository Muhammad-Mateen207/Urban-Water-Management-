# Urban Water Intelligence

**Phase 0 · Repository foundation** | Agent Based Modelling, UET Lahore

*An Agentic AI-Based Framework for Equitable and Adaptive Urban Water Distribution Under Scarcity*

Can supervised coordination improve essential water access and affordability during shortages? The planned simulator combines a fully 3D browser city, 100 persistent synthetic households and six AI roles. All comparisons require observed results. Nothing here connects to municipal infrastructure.

**What runs today** is a local verification suite for configuration, sources, Git hygiene, dependencies and TypeScript contracts. The application, server, simulation, browser tests and live provider are future work. There is no dev server or production build yet.

## Windows setup

Use PowerShell 7.4+ in the repository root with Git, CPython 3.14 (including pip and venv), Node 24 and npm 11 on PATH. Verified versions are in the [journal](docs/progress.md).

```powershell
git clone https://github.com/Muhammad-Mateen207/Urban-Water-Management-.git .\uwi-check
Set-Location .\uwi-check
```

Skip the clone step if already in a checkout. Install from the committed locks. The first setup requires access to PyPI and the npm registry or a populated package cache. No global package installation, virtual environment activation, provider account or .env file is needed.

```powershell
python -m venv .tools
.\.tools\Scripts\python.exe -m pip install --disable-pip-version-check --only-binary=:all: uv==0.14.0
.\.tools\Scripts\uv.exe --version
.\.tools\Scripts\uv.exe sync --project backend --locked --no-python-downloads --no-build --link-mode=copy
npm.cmd --prefix frontend ci --ignore-scripts --no-audit --no-fund
```

The bootstrap tool lives in `.tools`, Python test packages in `backend/.venv` and TypeScript in `frontend/node_modules`. Repeat the last two install commands when the locks change. Use [uv locked sync](https://docs.astral.sh/uv/concepts/projects/sync/) and [npm ci](https://docs.npmjs.com/cli/v11/commands/npm-ci/) for routine setup.

## Verify locally or in Windows CI

```powershell
pwsh -NoProfile -File .\scripts\verify.ps1
```

The [script](scripts/verify.ps1) stops on a failed native command. It checks the Python lock and environment offline, runs [pytest](https://docs.pytest.org/en/stable/getting-started.html), lists the direct npm dependency and runs [TypeScript](https://www.typescriptlang.org/docs/handbook/tsconfig-json.html) without emitting JavaScript. Public checkouts skip the private document integrity test. If any original is present, the test requires all three and verifies each hash. Run these commands individually for diagnosis.

```powershell
.\.tools\Scripts\uv.exe lock --project backend --check --offline --no-cache
.\.tools\Scripts\uv.exe sync --project backend --locked --check --offline --no-cache --no-python-downloads
.\backend\.venv\Scripts\python.exe -m pytest -q backend/tests tests
npm.cmd --prefix frontend ls --depth=0
npm.cmd --prefix frontend run typecheck
```

## Repository guide

| Path | Purpose |
| --- | --- |
| [AGENTS.md](AGENTS.md) and [blueprint](docs/Urban_Water_Intelligence_Blueprint.md) | Scope, phases and acceptance gates |
| [Source manifest](docs/source/SHA256SUMS) | Checksums only. The original PDF and two Word files stay in the private local workspace |
| [Architecture](docs/architecture.md) and [data dictionary](docs/data_dictionary.md) | Planned responsibilities, approval boundary, units and contracts |
| [Research protocol](docs/experiment_protocol.md) | Matched comparisons, outcomes and evidence requirements |
| [Defaults](backend/app/defaults.toml) and [.env.example](.env.example) | Local-only settings and empty backend placeholders |
| `backend/app`, `frontend/src` | Reserved modules and initial configuration and type contracts |
| `data/{synthetic,provenance}`, `experiments/{configs,outputs,analysis}` | Future labeled inputs, frozen configurations and local results |
| `backend/tests`, `frontend/tests`, `tests` | Backend, compile-time and cross-repository checks |
| [Decisions](docs/decisions.md), [progress](docs/progress.md), [verification record](docs/verification.md) | Rationale, next gate, commands and files |

Keep credentials out of the browser, Git and logs. **Paid API budget is zero.** Leave the template blank. No inference occurs during setup or verification. Keep unpublished runs backed up separately because Git ignores their contents.

Phase 1 requires user verification of this foundation. See the [next acceptance checklist](docs/progress.md#phase-1-acceptance-checklist).
