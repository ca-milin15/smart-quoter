param(
    [int]$MaxAttempts = 20,
    [int]$RetryDelaySeconds = 1
)

$ErrorActionPreference = "Stop"

$stateDirectory = Join-Path $env:TEMP "smart-quoter-local-lambdas"
$stateFile = Join-Path $stateDirectory "services.json"
if (-not (Test-Path -LiteralPath $stateFile)) {
    throw "No local services manifest found. Run backend\scripts\start-local.ps1 first."
}

$curlCommand = Get-Command curl.exe -ErrorAction Stop
$manifest = Get-Content -LiteralPath $stateFile -Raw | ConvertFrom-Json
$failures = @()

foreach ($service in $manifest.services) {
    $url = "http://127.0.0.1:$($service.port)/health"
    $healthy = $false

    for ($attempt = 1; $attempt -le $MaxAttempts; $attempt++) {
        $responseText = & $curlCommand.Source `
            --silent `
            --show-error `
            --fail `
            --connect-timeout 2 `
            --max-time 4 `
            $url 2>$null
        $curlExitCode = $LASTEXITCODE

        if ($curlExitCode -eq 0) {
            try {
                $response = ($responseText -join "`n") | ConvertFrom-Json
                if ($response.status -eq "ok") {
                    Write-Host "[healthy] $($service.name) $url $($responseText -join '')"
                    $healthy = $true
                    break
                }
            }
            catch {
                $response = $null
            }
        }

        if ($attempt -lt $MaxAttempts) {
            Start-Sleep -Seconds $RetryDelaySeconds
        }
    }

    if (-not $healthy) {
        $failures += "$($service.name) at $url"
        Write-Host "[unhealthy] $($service.name) did not return status=ok."
    }
}

if ($failures.Count -gt 0) {
    throw "Health checks failed: $($failures -join ', '). Check logs under $stateDirectory\logs."
}

Write-Host "All $($manifest.services.Count) health checks passed."
