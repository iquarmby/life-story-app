$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath "$PSScriptRoot\..\backend"
& ..\.venv\Scripts\python.exe -m app.main
exit $LASTEXITCODE
