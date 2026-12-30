$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath "$PSScriptRoot\.."
if (!(Test-Path .venv\Scripts\python.exe)) {
    py -3.12 -m venv .venv
    if ($LASTEXITCODE) { throw 'Python 3.12 environment creation failed' }
}
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.lock -e "backend[dev]"
if ($LASTEXITCODE) { throw 'Backend install failed' }
Set-Location app
flutter pub get --enforce-lockfile
if ($LASTEXITCODE) { throw 'Flutter install failed' }
