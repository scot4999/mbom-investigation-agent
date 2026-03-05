# PowerShell script to set up Windows Task Scheduler for MBOM Investigation Agent
# Alternative to the batch script with more flexibility

Write-Host "===============================================================" -ForegroundColor Cyan
Write-Host "MBOM Investigation Agent - Task Scheduler Setup (PowerShell)" -ForegroundColor Cyan
Write-Host "===============================================================" -ForegroundColor Cyan
Write-Host ""

# Get script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
$PythonScript = Join-Path $ProjectDir "src\mbom_investigation_agent.py"
$VenvPython = Join-Path $ProjectDir "venv\Scripts\python.exe"
$LogFile = Join-Path $ProjectDir "logs\scheduled_run.log"

Write-Host "Project Directory: $ProjectDir"
Write-Host "Python Script: $PythonScript"
Write-Host "Virtual Env Python: $VenvPython"
Write-Host ""

# Check if Python script exists
if (-not (Test-Path $PythonScript)) {
    Write-Host "ERROR: Main script not found at $PythonScript" -ForegroundColor Red
    Write-Host "Please ensure the project is set up correctly."
    pause
    exit 1
}

# Check if virtual environment exists
if (-not (Test-Path $VenvPython)) {
    Write-Host "WARNING: Virtual environment not found at $VenvPython" -ForegroundColor Yellow
    Write-Host "Please create virtual environment first with:"
    Write-Host "  python -m venv venv"
    Write-Host "  venv\Scripts\activate"
    Write-Host "  pip install -r requirements.txt"
    pause
    exit 1
}

Write-Host "Creating scheduled task..." -ForegroundColor Green
Write-Host ""

# Define task action
$Action = New-ScheduledTaskAction -Execute $VenvPython -Argument "`"$PythonScript`"" -WorkingDirectory $ProjectDir

# Define task trigger (daily at 9 AM)
$Trigger = New-ScheduledTaskTrigger -Daily -At "9:00AM"

# Define task settings
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries

# Define task principal (run as current user)
$Principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType S4U

# Create the task
try {
    $Task = New-ScheduledTask -Action $Action -Trigger $Trigger -Settings $Settings -Principal $Principal -Description "Daily MBOM Investigation Agent - Checks Databricks emails and investigates missing MBOM parts"

    # Register the task
    Register-ScheduledTask -TaskName "MBOM Investigation Agent" -InputObject $Task -Force

    Write-Host ""
    Write-Host "===============================================================" -ForegroundColor Green
    Write-Host "SUCCESS: Scheduled task created!" -ForegroundColor Green
    Write-Host "===============================================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Task Name: MBOM Investigation Agent"
    Write-Host "Schedule: Daily at 9:00 AM EST"
    Write-Host "User: $env:USERNAME"
    Write-Host ""
    Write-Host "To view the task in Task Scheduler:" -ForegroundColor Yellow
    Write-Host "  1. Open Task Scheduler (taskschd.msc)"
    Write-Host "  2. Look for 'MBOM Investigation Agent'"
    Write-Host ""
    Write-Host "To run the task manually:" -ForegroundColor Yellow
    Write-Host "  Start-ScheduledTask -TaskName 'MBOM Investigation Agent'"
    Write-Host ""
    Write-Host "To view task history:" -ForegroundColor Yellow
    Write-Host "  Get-ScheduledTask -TaskName 'MBOM Investigation Agent' | Get-ScheduledTaskInfo"
    Write-Host ""
    Write-Host "To delete the task:" -ForegroundColor Yellow
    Write-Host "  Unregister-ScheduledTask -TaskName 'MBOM Investigation Agent' -Confirm:$false"
    Write-Host ""

} catch {
    Write-Host ""
    Write-Host "ERROR: Failed to create scheduled task" -ForegroundColor Red
    Write-Host $_.Exception.Message
    Write-Host ""
    Write-Host "You may need to run this script as Administrator" -ForegroundColor Yellow
    pause
    exit 1
}

pause
