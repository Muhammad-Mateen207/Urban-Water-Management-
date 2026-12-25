# Phase 0 verification record

This historical record describes the private checkout before GitHub publication. The public repository omits the original PDF and Word files. See the [README](../README.md) for public setup and testing.

The verification target was local commit `d6e543c` on `main`. Only the journal and this record followed. See [results and next gate](progress.md). No application or experiment ran.

## Inventory

Five inputs already existed. The two directory names changed case from `Docs/Source` to `docs/source`. The instruction file and blueprint retained their byte content, as did the PDF and both DOCX files. All five matched their original SHA-256 digests in the clean checkout. The three research hashes are in [SHA256SUMS](source/SHA256SUMS).

The 46 new tracked files comprise the following 22 working files and 24 directory markers.

```text
.env.example
.gitattributes
.gitignore
README.md
backend/app/defaults.toml
backend/pyproject.toml
backend/tests/unit/test_foundation.py
backend/uv.lock
docs/architecture.md
docs/data_dictionary.md
docs/decisions.md
docs/experiment_protocol.md
docs/progress.md
docs/source/SHA256SUMS
docs/verification.md
frontend/package.json
frontend/package-lock.json
frontend/src/api/contracts.ts
frontend/tests/contracts.test.ts
frontend/tsconfig.json
scripts/verify.ps1
tests/test_repository.py
```

Each directory below contains a tracked `.gitkeep` so that it survives cloning.

```text
backend/app/domain
backend/app/simulation
backend/app/policies
backend/app/agents
backend/app/orchestration
backend/app/providers
backend/app/optimization
backend/app/validation
backend/app/research
backend/app/persistence
backend/app/api
backend/tests/fixtures
backend/tests/integration
backend/tests/research
frontend/src/city
frontend/src/views
frontend/src/components
frontend/src/state
frontend/public/assets
data/synthetic
data/provenance
experiments/configs
experiments/outputs
experiments/analysis
```

Git metadata, `.tools`, `backend/.venv`, `frontend/node_modules`, bytecode and test caches are local only. The temporary source review images and clone were removed.

## Command record

This is a record of actions, not a setup script. Use the [README](../README.md) for repeatable setup. Repeated reads and output formatting are grouped. File authoring used the workspace patch tool. Commands ran in PowerShell from the repository root unless indicated.

### Inspection and document review

```powershell
Get-Location
Get-ChildItem -Force
Get-ChildItem docs -Recurse -File
Get-Content -Raw -Encoding UTF8 AGENTS.md
Get-Content -Raw -Encoding UTF8 Docs/Urban_Water_Intelligence_Blueprint.md
Get-Command python,py,uv,node,npm.cmd,git,pdftotext,pdfinfo,pdftoppm,soffice
Get-Command -All python.exe,tsc.cmd,playwright.cmd,ruff.exe,pytest.exe
Get-Command tar.exe,pwsh
Get-PSDrive E
[System.Environment]::OSVersion.VersionString
[System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture
[System.Runtime.InteropServices.RuntimeInformation]::OSDescription
$PSVersionTable.PSVersion
Get-ComputerInfo -Property WindowsProductName,OsName,OsArchitecture,OsVersion
Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' | Select-Object DisplayVersion,EditionId,CurrentBuild,UBR
python --version
py -0p
python -m pip --version
python -m pip list | Select-String 'docx|pdf|pytest|uvicorn|fastapi|pydantic|ortools|langgraph|numpy|pandas|ruff|uv '
python -c "import sqlite3,sys;print(sys.executable,sqlite3.sqlite_version)"
node --version
npm.cmd --version
git --version
git status --short --branch
git config --get user.name | ForEach-Object { 'Author name set' }
git config --get user.email | ForEach-Object { 'Author email set' }
pdfinfo Docs/Source/Project_Research.pdf
Get-ChildItem Docs/Source/*,Docs/*.md,AGENTS.md -File | Get-FileHash
$root = (Get-Item (Get-Command pdfinfo).Source).Directory.Parent.Parent.Parent.Parent
$reader = "$root/python/python.exe"
$env:PYTHONIOENCODING = 'utf-8'
& $reader -c "import pypdf; print('\n'.join(p.extract_text() for p in pypdf.PdfReader('Docs/Source/Project_Research.pdf').pages))"
& $reader -c "import docx,glob; docs=[docx.Document(f) for f in glob.glob('Docs/Source/*.docx')]; print('\n'.join(p.text for d in docs for p in d.paragraphs)); print('\n'.join(' | '.join(c.text for c in r.cells) for d in docs for t in d.tables for r in t.rows))"
New-Item -ItemType Directory -Path tmp/review
pdftoppm -scale-to 860 -f 8 -l 9 -png Docs/Source/Project_Research.pdf tmp/review/research
```

The folder initially had no Git repository. CIM access failed, so the OS check used .NET and the registry. A path join failed while locating the bundled reader and was corrected using the parent directories above. The runtime's PDF and Documents guides were read with Get-Content. The reader used pypdf 6.21.4 for all nine pages and python-docx 1.2.0 for both documents, including all nine tables. Long passages were read in sections. ZIP and PIL inspection identified embedded figures. PowerShell ZipFile.OpenRead and ZipFileExtensions.ExtractToFile extracted the media for local inspection of the architecture diagram and lecture evaluation examples. No document dependencies were installed into the project.

### Initialization and installation

```powershell
$ErrorActionPreference = 'Stop'
Rename-Item -LiteralPath Docs/Source -NewName source
Rename-Item -LiteralPath Docs -NewName docs
Get-ChildItem -Name
Get-ChildItem docs -Name
git init -b main
git status -sb
git remote -v
npm.cmd cache ls typescript
python -m pip cache list
python -m pip index versions uv --retries 1 --timeout 6 --disable-pip-version-check | Select-Object -First 1
python -m pip index versions pytest --retries 1 --timeout 6 --disable-pip-version-check | Select-Object -First 1
npm.cmd view typescript version --fetch-retries=0 --fetch-timeout=6000
python -m venv .tools
.\.tools\Scripts\python.exe -m pip install --disable-pip-version-check --only-binary=:all: uv==0.14.0
.\.tools\Scripts\uv.exe --version
.\.tools\Scripts\uv.exe lock --project backend --no-python-downloads --no-build
if ($LASTEXITCODE -eq 0) { .\.tools\Scripts\uv.exe sync --project backend --locked --no-python-downloads --no-build }
npm.cmd --prefix frontend install --package-lock-only --ignore-scripts --no-audit --no-fund
if ($LASTEXITCODE -eq 0) { npm.cmd --prefix frontend ci --ignore-scripts --no-audit --no-fund }
.\backend\.venv\Scripts\python.exe -m pytest --version
.\frontend\node_modules\.bin\tsc.cmd --version
git check-ignore -v .env backend/.env frontend/.env.local experiments/outputs/a.json backend/.venv/ .tools/ frontend/node_modules/
git config --get core.autocrlf
git check-attr text eol -- AGENTS.md docs/Urban_Water_Intelligence_Blueprint.md
.\.tools\Scripts\uv.exe lock --project backend --check --offline
.\.tools\Scripts\uv.exe lock --project backend --check --offline --no-cache
pwsh -NoProfile -File .\scripts\verify.ps1
```

Sandbox DNS blocked both registries. Authorized registry access succeeded after a transient PyPI timeout. uv copied files when hard links were unavailable. The uncached lock check succeeded after a sandbox cache write error. The documented install explicitly selects copy mode and verification uses `--no-cache`. Reviewed the official [venv](https://docs.python.org/3.14/library/venv.html), [uv](https://docs.astral.sh/uv/concepts/projects/config/), [pytest](https://docs.pytest.org/en/stable/getting-started.html), [npm](https://docs.npmjs.com/cli/v11/commands/npm-ci/) and [TypeScript](https://www.typescriptlang.org/docs/handbook/tsconfig-json.html) documentation before pinning tools.

### Git and clean checkout

```powershell
git status --short -uall
git add -- .env.example .gitattributes .gitignore AGENTS.md README.md backend data docs experiments frontend scripts tests
git diff --cached --stat
git diff --cached --check -- . ':(exclude)AGENTS.md' ':(exclude)docs/Urban_Water_Intelligence_Blueprint.md'
git ls-files --stage | Measure-Object
git grep --cached -I -l -E '(gsk_[A-Za-z0-9]{12,}|sk-[A-Za-z0-9]{16,}|BEGIN [A-Z ]*PRIVATE KEY|GROQ_API_KEY=.+)' -- .
if ($LASTEXITCODE -eq 1) { 'No matches in tracked text' }
$ErrorActionPreference = 'Stop'
git grep --cached -I -l -E '(gsk_[A-Za-z0-9]{12,}|sk-[A-Za-z0-9]{16,}|BEGIN [A-Z ]*PRIVATE KEY|^GROQ_API_KEY=.+)' -- .
if ($LASTEXITCODE -ne 1) { throw 'Review staged text' }
git diff --cached --check -- . ':(exclude)AGENTS.md' ':(exclude)docs/Urban_Water_Intelligence_Blueprint.md'
if ($LASTEXITCODE -ne 0) { throw 'Review changed files' }
git commit -q -m "Establish Phase 0 foundation, locked tools and research contracts"
if ($LASTEXITCODE -ne 0) { throw 'Commit failed' }
git log -1 --oneline
git status --short --branch
git clone --no-local . tmp/phase0-check
```

The sandbox blocked the first index lock. The retry staged 50 files. The first pattern scan matched the empty key assertion in the test. An anchored assignment check found no credential matches in the staged text. These are limited pattern checks, not a comprehensive secret audit. Original Markdown was excluded from whitespace checks to preserve original formatting.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location -LiteralPath tmp/phase0-check
python -m venv .tools
.\.tools\Scripts\python.exe -m pip install --disable-pip-version-check --only-binary=:all: uv==0.14.0
.\.tools\Scripts\uv.exe --version
.\.tools\Scripts\uv.exe sync --project backend --locked --no-python-downloads --no-build --link-mode=copy
npm.cmd --prefix frontend ci --ignore-scripts --no-audit --no-fund
pwsh -NoProfile -File .\scripts\verify.ps1
git status --short --branch
Get-FileHash docs/source/*.docx,docs/source/*.pdf,docs/Urban_Water_Intelligence_Blueprint.md,AGENTS.md | Select-Object -ExpandProperty Hash
```

The fresh checkout used the same machine and available caches, with new virtual environments and npm installation. The script ran the following individual checks in both checkouts.

```powershell
.\.tools\Scripts\uv.exe lock --project backend --check --offline --no-cache
.\.tools\Scripts\uv.exe sync --project backend --locked --check --offline --no-cache --no-python-downloads
.\backend\.venv\Scripts\python.exe -m pytest -q backend/tests tests
npm.cmd --prefix frontend ls --depth=0
npm.cmd --prefix frontend run typecheck
```

All passed. No remote CI job ran. Cleanup verified the absolute workspace paths with Resolve-Path, checked the temporary clone's HEAD and clean status, and used Remove-Item on the generated `tmp/review` and `tmp/phase0-check` directories and the empty `tmp` parent. The final run found all 29 local link targets, passed six tests in 0.10 s and passed type checking. Final checks from the original root follow.

```powershell
python -c "import pathlib,re; docs=[pathlib.Path('README.md'),*pathlib.Path('docs').glob('*.md')]; links=[p.parent / link.split('#')[0].replace('%20',' ') for p in docs for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')) if '://' not in link]; missing=[str(p) for p in links if not p.exists()]; print(len(links),'local targets, missing:',missing);assert not missing"
pwsh -NoProfile -File .\scripts\verify.ps1
git add -- docs/progress.md docs/verification.md
git diff --cached --check
git commit -m "Record Phase 0 clean-clone verification and acceptance gate"
git status --short --branch
git log -2 --oneline
git ls-files | Measure-Object
git remote -v
```
