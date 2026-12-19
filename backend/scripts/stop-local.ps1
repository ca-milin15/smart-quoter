$ErrorActionPreference = "Stop"

$stateDirectory = Join-Path $env:TEMP "smart-quoter-local-lambdas"
$stateFile = Join-Path $stateDirectory "services.json"
if (-not (Test-Path -LiteralPath $stateFile)) {
    Write-Host "No local services manifest found; nothing to stop."
    return
}

$manifest = Get-Content -LiteralPath $stateFile -Raw | ConvertFrom-Json
foreach ($service in $manifest.services) {
    $process = Get-Process -Id ([int]$service.pid) -ErrorAction SilentlyContinue
    if ($null -eq $process) {
        Write-Host "$($service.name) is already stopped."
        continue
    }

    $expectedStart = ([DateTime]$service.started_at).ToUniversalTime()
    $actualStart = $process.StartTime.ToUniversalTime()
    if ($actualStart -ne $expectedStart) {
        Write-Warning "PID $($service.pid) no longer matches $($service.name); leaving it untouched."
        continue
    }

    if ($process.Path -and $process.Path -ne $service.executable) {
        Write-Warning "PID $($service.pid) executable differs from the recorded service; leaving it untouched."
        continue
    }

    Stop-Process -Id ([int]$service.pid) -ErrorAction Stop
    Write-Host "Stopped $($service.name) (PID $($service.pid))."
}

Remove-Item -LiteralPath $stateFile -Force
Write-Host "Process manifest removed. Logs remain under $stateDirectory\logs."
