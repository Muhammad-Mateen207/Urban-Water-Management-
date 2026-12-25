# Local and CI entry point. Requires PowerShell 7.4+ and the locked installs.
#Requires -Version 7.4
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true

Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    .\.tools\Scripts\uv.exe lock --project backend --check --offline --no-cache
    .\.tools\Scripts\uv.exe sync --project backend --locked --check --offline --no-cache --no-python-downloads
    .\backend\.venv\Scripts\python.exe -m pytest -q backend/tests tests
    npm.cmd --prefix frontend ls --depth=0
    npm.cmd --prefix frontend run typecheck
    npm.cmd --prefix frontend run build
    npm.cmd --prefix frontend run test:e2e
} finally {
    Pop-Location
}
