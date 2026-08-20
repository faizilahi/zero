# Register a Windows Task Scheduler job that starts the APScheduler service at logon.
# Run from an elevated PowerShell: powershell -ExecutionPolicy Bypass -File .\scripts\windows\install-task-scheduler.ps1

$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

$action = New-ScheduledTaskAction -Execute $python -Argument "-m app.main scheduler" -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -AtLogOn
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5)
Register-ScheduledTask -TaskName "FaizElahiJobHunter" -Action $action -Trigger $trigger -Settings $settings -Description "Twice-daily remote US data/AI job search (times from config.yaml)" -Force
Write-Host "Registered Task Scheduler job 'FaizElahiJobHunter'."
Write-Host "It starts the long-running scheduler, which fires at the times in config.yaml."
