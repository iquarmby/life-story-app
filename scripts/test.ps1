$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath "$PSScriptRoot\.."
.\.venv\Scripts\python.exe -m pytest backend/tests -q
if ($LASTEXITCODE) { throw 'Backend tests failed' }
Set-Location app
flutter analyze --no-pub
if ($LASTEXITCODE) { throw 'Flutter analysis failed' }
flutter test --no-pub -r expanded
if ($LASTEXITCODE) { throw 'Flutter tests failed' }
