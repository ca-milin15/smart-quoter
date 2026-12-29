param(
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"

$scriptsDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDirectory = Split-Path -Parent $scriptsDirectory
$repositoryDirectory = Split-Path -Parent $backendDirectory
$stateDirectory = Join-Path $env:TEMP "smart-quoter-local-lambdas"
$logsDirectory = Join-Path $stateDirectory "logs"
$stateFile = Join-Path $stateDirectory "services.json"
$appsFile = Join-Path $scriptsDirectory "apps.json"
$stopScript = Join-Path $scriptsDirectory "stop-local.ps1"

if (Test-Path -LiteralPath $stateFile) {
    throw "A local services manifest already exists. Run backend\scripts\stop-local.ps1 first."
}

$pythonCommand = Get-Command $Python -ErrorAction Stop
$pythonExecutable = $pythonCommand.Source
& $pythonExecutable -c "import fastapi, mangum, uvicorn, boto3"
if ($LASTEXITCODE -ne 0) {
    throw "Python dependencies are missing. Run python -m pip install -r backend\scripts\requirements.txt."
}

$apps = Get-Content -LiteralPath $appsFile -Raw | ConvertFrom-Json
if (-not (Test-Path -LiteralPath $logsDirectory)) {
    New-Item -Path $logsDirectory -ItemType Directory -Force | Out-Null
}
$reportsDirectory = Join-Path $stateDirectory "reports"
$localEnvironment = @(
    "SMART_QUOTER_LOCAL_MODE",
    "SMART_QUOTER_STATE_PATH",
    "SMART_QUOTER_REPORT_DIR"
)
$previousEnvironment = @{}
foreach ($name in $localEnvironment) {
    $previousEnvironment[$name] = [Environment]::GetEnvironmentVariable(
        $name,
        "Process"
    )
}
$env:SMART_QUOTER_LOCAL_MODE = "1"
$env:SMART_QUOTER_STATE_PATH = Join-Path $stateDirectory "quote-state.sqlite3"
$env:SMART_QUOTER_REPORT_DIR = $reportsDirectory

$trackedServices = @()

try {
    foreach ($app in $apps) {
        $listener = [System.Net.Sockets.TcpListener]::new(
            [System.Net.IPAddress]::Loopback,
            [int]$app.port
        )
        try {
            $listener.Start()
        }
        catch {
            throw "Port $($app.port) for '$($app.name)' is already in use."
        }
        finally {
            $listener.Stop()
        }

        $stdoutLog = Join-Path $logsDirectory "$($app.name).out.log"
        $stderrLog = Join-Path $logsDirectory "$($app.name).err.log"
        $arguments = @(
            "-m", "uvicorn", $app.module,
            "--host", "127.0.0.1",
            "--port", [string]$app.port
        )
        $process = Start-Process `
            -FilePath $pythonExecutable `
            -ArgumentList $arguments `
            -WorkingDirectory $repositoryDirectory `
            -PassThru `
            -WindowStyle Hidden `
            -RedirectStandardOutput $stdoutLog `
            -RedirectStandardError $stderrLog

        Start-Sleep -Milliseconds 300
        $runningProcess = Get-Process -Id $process.Id -ErrorAction SilentlyContinue
        if ($null -eq $runningProcess) {
            throw "Uvicorn for '$($app.name)' exited during startup. See $stderrLog"
        }

        $trackedServices += [PSCustomObject]@{
            name = $app.name
            module = $app.module
            port = [int]$app.port
            pid = [int]$process.Id
            executable = $pythonExecutable
            started_at = $runningProcess.StartTime.ToUniversalTime().ToString("o")
            stdout_log = $stdoutLog
            stderr_log = $stderrLog
        }

        $manifest = [PSCustomObject]@{
            services = @($trackedServices)
        } | ConvertTo-Json -Depth 5
        [System.IO.File]::WriteAllText(
            $stateFile,
            $manifest,
            [System.Text.UTF8Encoding]::new($false)
        )

        Write-Host "Started $($app.name) (PID $($process.Id)) at http://127.0.0.1:$($app.port)"
    }

    Write-Host "All services started. Run backend\scripts\check-health.ps1 to verify them."
    Write-Host "Logs and process state: $stateDirectory"
}
catch {
    $startupError = $_
    if (Test-Path -LiteralPath $stateFile) {
        try {
            & $stopScript
        }
        catch {
            Write-Warning "Automatic cleanup failed. Run backend\scripts\stop-local.ps1 manually."
        }
    }
    throw $startupError
}
finally {
    foreach ($name in $localEnvironment) {
        [Environment]::SetEnvironmentVariable(
            $name,
            $previousEnvironment[$name],
            "Process"
        )
    }
}
