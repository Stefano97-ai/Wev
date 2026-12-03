$ErrorActionPreference = 'Stop'
$appRoot = $PSScriptRoot
$pidFile = Join-Path $appRoot '.venv\sipra.pid'
if (Test-Path -LiteralPath $pidFile) {
    $serviceId = [int](Get-Content -LiteralPath $pidFile)
    $process = Get-CimInstance Win32_Process -Filter "ProcessId = $serviceId"
    if ($process -and $process.ExecutablePath -eq (Join-Path $appRoot '.venv\Scripts\python.exe') -and $process.CommandLine -like '*server.py*') {
        Stop-Process -Id $serviceId
    }
}
& 'C:\Program Files\PostgreSQL\18\bin\pg_ctl.exe' -D (Join-Path $appRoot 'data\postgres') -m fast -w stop
