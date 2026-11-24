param([switch]$CheckOnly)

$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..\..'))
$location = Get-Content -LiteralPath (Join-Path $projectRoot '.analysis\revocation-manual-location.json') -Raw | ConvertFrom-Json
$workspacePath = (Resolve-Path -LiteralPath $location.workspace).Path
$analysisPath = [IO.Path]::GetFullPath((Join-Path $projectRoot '.analysis')) + '\'
if (-not $workspacePath.StartsWith($analysisPath, [StringComparison]::OrdinalIgnoreCase) -or
    -not ([IO.Path]::GetFileName($workspacePath)).StartsWith('review-isolated-revocation-manual-')) {
    throw 'REFUSED: workspace is outside this Story 1.6 isolated environment.'
}

$listeners = @(Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 8016 -State Listen -ErrorAction SilentlyContinue)
if ($listeners.Count -eq 0) {
    Write-Output 'ALREADY STOPPED: port 8016 is free.'
    exit 0
}
if ($listeners.Count -ne 1) { throw 'REFUSED: unexpected listener count.' }

$serviceProcessId = [int]$listeners[0].OwningProcess
$serviceProcess = Get-CimInstance Win32_Process -Filter "ProcessId = $serviceProcessId"
$expectedArguments = (Join-Path $projectRoot 'scripts\verify_revocation_runtime.py') +
    ' --serve --workspace ' + $workspacePath + ' --mode demo --port 8016'
if ($serviceProcess.Name -ne 'python.exe' -or
    -not $serviceProcess.CommandLine -or
    $serviceProcess.CommandLine.IndexOf($expectedArguments, [StringComparison]::OrdinalIgnoreCase) -lt 0) {
    throw 'REFUSED: port 8016 does not belong to this exact isolated service.'
}
if ($CheckOnly) {
    Write-Output "CHECK ONLY: verified isolated service PID $serviceProcessId; no process stopped."
    exit 0
}

# Recheck PID identity immediately before stopping; never stop all Python processes.
$currentProcess = Get-CimInstance Win32_Process -Filter "ProcessId = $serviceProcessId"
if (-not $currentProcess -or $currentProcess.CreationDate -ne $serviceProcess.CreationDate -or
    $currentProcess.CommandLine -ne $serviceProcess.CommandLine) {
    throw 'REFUSED: process identity changed; inspect again.'
}
Stop-Process -Id $serviceProcessId -ErrorAction Stop
Start-Sleep -Milliseconds 500
$remaining = @(Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 8016 -State Listen -ErrorAction SilentlyContinue)
if ($remaining.Count -gt 0) { throw 'Port 8016 is still in use; inspect before restarting.' }
Write-Output 'STOPPED: isolated Story 1.6 service; port 8016 is free.'
