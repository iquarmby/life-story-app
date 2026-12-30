$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath "$PSScriptRoot\.."
$root = (Get-Location).Path
$python = Join-Path $root '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python)) { throw 'Run scripts/setup.ps1 first.' }
Push-Location app
try {
    flutter build web --no-pub --no-web-resources-cdn --pwa-strategy=none
    if ($LASTEXITCODE) { throw 'Flutter build failed.' }
} finally { Pop-Location }
if (Get-NetTCPConnection -State Listen -LocalPort 5173,8000 -ErrorAction SilentlyContinue) {
    throw 'Ports 5173 or 8000 are in use. Close earlier test server windows before starting again.'
}
Write-Host 'Life in Eight Songs - local practice' -ForegroundColor Green
Write-Host 'Copy the session token from the backend window into the browser.'
Write-Host 'Keep both windows open. Close both windows when finished.'
Write-Host 'Use fictional test details only.'
Start-Process -FilePath 'powershell.exe' -WorkingDirectory $root -ArgumentList '-NoProfile -NoExit -File ".\scripts\start-backend.ps1"'
$ready = $false
for ($i=0; $i -lt 25; $i++) {
    Start-Sleep -Milliseconds 400
    if (Get-NetTCPConnection -State Listen -LocalPort 8000 -LocalAddress 127.0.0.1 -ErrorAction SilentlyContinue) {
        $ready=$true
        break
    }
}
if (!$ready) { throw 'Backend did not start. Check the backend window.' }
Start-Process -FilePath $python -WorkingDirectory $root -ArgumentList '-m http.server 5173 --bind 127.0.0.1 --directory app/build/web' -NoNewWindow -PassThru | ForEach-Object {
    $server = $_
    $ready = $false
    for ($i=0; $i -lt 30; $i++) {
        Start-Sleep -Milliseconds 300
        if ($server.HasExited) { throw 'Web server stopped before the page loaded.' }
        try {
            $page = Invoke-WebRequest -Uri 'http://localhost:5173/' -TimeoutSec 2
            $bootstrap = Invoke-WebRequest -Uri 'http://localhost:5173/flutter_bootstrap.js' -TimeoutSec 2
            $script = Invoke-WebRequest -Uri 'http://localhost:5173/main.dart.js' -TimeoutSec 2
            if ($page.StatusCode -eq 200 -and $bootstrap.StatusCode -eq 200 -and $script.StatusCode -eq 200 -and $page.Content.Contains('flutter_bootstrap.js')) {
                $ready = $true
                break
            }
        } catch { }
    }
    if (!$ready) { throw 'The local web page did not become ready. Close both windows and try again.' }
    $chrome = Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'
    if (Test-Path -LiteralPath $chrome) { Start-Process -FilePath $chrome -ArgumentList '--new-window','http://localhost:5173/' }
    else { Start-Process 'http://localhost:5173/' }
    $server.WaitForExit()
}
