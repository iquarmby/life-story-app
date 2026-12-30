$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath "$PSScriptRoot\..\app"
flutter build web --no-pub --no-web-resources-cdn --pwa-strategy=none
if ($LASTEXITCODE) { throw 'Web build failed' }
& ..\.venv\Scripts\python.exe -m http.server 5173 --bind 127.0.0.1 --directory build/web
exit $LASTEXITCODE
