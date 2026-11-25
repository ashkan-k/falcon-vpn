#Requires -Version 5.1
<#
.SYNOPSIS
    Stops the local Falcon processes started by start_local.ps1.
#>
[CmdletBinding()]
param()

$root = Split-Path -Parent $PSScriptRoot
$patterns = @('manage.py runserver', 'falconvpn_bot\main.py', 'main.py', 'marzban_tunnel.py')

foreach ($proc in Get-CimInstance Win32_Process | Where-Object { $_.CommandLine }) {
    foreach ($p in $patterns) {
        if ($proc.CommandLine -like "*$p*" -and $proc.CommandLine -like '*vpn_bot*') {
            try {
                Stop-Process -Id $proc.ProcessId -Force -ErrorAction Stop
                Write-Host "stopped PID $($proc.ProcessId): $p"
            } catch {
                Write-Host "could not stop PID $($proc.ProcessId): $($_.Exception.Message)"
            }
            break
        }
    }
}

$lock = Join-Path $root 'falconvpn_bot\.bot.lock'
if (Test-Path $lock) { Remove-Item $lock -Force; Write-Host 'removed .bot.lock' }
Write-Host 'done'
