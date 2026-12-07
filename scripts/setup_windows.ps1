#requires -Version 5.1
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root

Write-Host "Baby Mama Studio - Windows setup" -ForegroundColor Cyan
$Python = Get-Command python -ErrorAction SilentlyContinue
if (-not $Python) { throw "Python 3.11+ is required. Install Python, reopen PowerShell, and run this script again." }
$Version = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
$Parts = $Version.Split('.')
if ([int]$Parts[0] -lt 3 -or ([int]$Parts[0] -eq 3 -and [int]$Parts[1] -lt 11)) {
    throw "Python 3.11+ is required. Found $Version."
}
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    throw "FFmpeg is required for voice generation and media checks. Install FFmpeg, add it to PATH, reopen PowerShell, and retry."
}
if (-not (Get-Command ffprobe -ErrorAction SilentlyContinue)) {
    throw "FFprobe is required for media checks. It is normally installed with FFmpeg; add its folder to PATH and retry."
}

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created local .env from .env.example."
}
# Keep all external publishing switched off during setup.
$EnvText = Get-Content ".env" -Raw
foreach ($Name in @("PUBLISHING_ENABLED", "AUTO_PUBLISH")) {
    if ($EnvText -match "(?m)^$Name=.*$") {
        $EnvText = [regex]::Replace($EnvText, "(?m)^$Name=.*$", "$Name=false")
    } else {
        $EnvText += "`r`n$Name=false"
    }
}
Set-Content ".env" $EnvText -Encoding UTF8

Write-Host "Installing local app and optional voice dependencies..."
& python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }
& python -m pip install -r requirements-media.txt
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }

Write-Host "Installing development checks..."
& python -m pip install -r requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw "Development dependency installation failed." }

Write-Host "Running the full project test suite..."
& python -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "Project tests failed. Setup stopped before launching the dashboard." }

Write-Host "Checking the 100-episode catalogue..."
& python scripts/verify_catalogue.py
if ($LASTEXITCODE -ne 0) { throw "Catalogue verification failed." }

Write-Host "Preparing all 100 written episode packs..."
& python scripts/export_all_scripts.py
if ($LASTEXITCODE -ne 0) { throw "Episode pack export failed." }

$EscapedRoot = $Root.Replace("'", "''")
$ApiCommand = "Set-Location -LiteralPath '$EscapedRoot'; python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
$WorkerCommand = "Set-Location -LiteralPath '$EscapedRoot'; python -m app.worker"
Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-Command", $ApiCommand)
Start-Sleep -Seconds 3
Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-Command", $WorkerCommand)
Start-Sleep -Seconds 2
Start-Process "http://127.0.0.1:8000"

Write-Host ""
Write-Host "Setup launched. Dashboard: http://127.0.0.1:8000" -ForegroundColor Green
Write-Host "100 written episode packs are in storage\preproduction\BM-001 through BM-100."
Write-Host "Publishing remains OFF. This app creates scripts and optional voice audio; it does not generate finished animation by itself."
