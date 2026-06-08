# 本地环境健康检查
$ErrorActionPreference = "Continue"
$Root = Split-Path $PSScriptRoot -Parent

Write-Host ""
Write-Host "=== Project ==="
Write-Host $Root

function Test-PythonEnv {
    param([string]$Name, [string]$PythonExe, [string[]]$Imports)
    Write-Host ""
    Write-Host "=== $Name ==="
    if (-not (Test-Path $PythonExe)) {
        Write-Host "FAIL: not found $PythonExe"
        return $false
    }
    $importStr = ($Imports -join ",")
    & $PythonExe -c "import $importStr; print('OK:', '$importStr')"
    return ($LASTEXITCODE -eq 0)
}

$ok = $true
$rootVenv = Join-Path $Root ".venv\Scripts\python.exe"

if (Test-Path $rootVenv) {
    $ok = (Test-PythonEnv "unified .venv" $rootVenv @("flask","pymysql","sklearn","requests","bs4","pandas")) -and $ok
} else {
    Write-Host ""
    Write-Host "=== unified .venv ==="
    Write-Host "FAIL: not found — run scripts/setup_venv.ps1 first"
    $ok = $false
}

Write-Host ""
Write-Host "=== Data ==="
$csv = Join-Path $Root "crawler\data_output\merged_weather_data.csv"
if (Test-Path $csv) {
    $sizeMB = [math]::Round((Get-Item $csv).Length / 1MB, 2)
    Write-Host "OK: merged_weather_data.csv ${sizeMB} MB"
} else {
    Write-Host "WARN: CSV missing — run crawler first"
}

Write-Host ""
if ($ok) { Write-Host "RESULT: local env OK" } else { Write-Host "RESULT: check failures above" }
