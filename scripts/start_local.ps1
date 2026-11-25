#Requires -Version 5.1
<#
.SYNOPSIS
    Runs the Falcon VPN project locally: SSH tunnel -> Marzban, Django panel, Telegram bot.

.DESCRIPTION
    - Marzban API is only exposed on the VPS loopback, so a tunnel to 127.0.0.1:18000 is
      started first (scripts/marzban_tunnel.py). Both .env files point at that port.
    - Panel:  http://127.0.0.1:8000/falcon/login/
    - Bot:    uses the local test token (@test_falcon_amir_bot), never the production bot.
    Logs land in <project>\logs\.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\start_local.ps1
    powershell -ExecutionPolicy Bypass -File scripts\start_local.ps1 -NoTunnel
#>
[CmdletBinding()]
param(
    [switch]$NoTunnel,
    [int]$PanelPort = 8000
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$logs = Join-Path $root 'logs'
New-Item -ItemType Directory -Force -Path $logs | Out-Null

function Test-PortBusy([int]$port) {
    $conn = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    return [bool]$conn
}

function Start-Logged($file, $workingDir, $arguments, $outLog) {
    # paths with spaces must be quoted or the child process sees them split apart
    $quoted = ($arguments | ForEach-Object { if ($_ -match '\s') { '"{0}"' -f $_ } else { $_ } }) -join ' '
    Start-Process -FilePath $file -ArgumentList $quoted -WorkingDirectory $workingDir `
        -RedirectStandardOutput $outLog -RedirectStandardError ($outLog -replace '\.log$', '.err.log') `
        -WindowStyle Hidden
}

# 1) tunnel
if (-not $NoTunnel) {
    if (Test-PortBusy 18000) {
        Write-Host '[tunnel] already listening on 18000'
    } else {
        $py = (Get-Command python).Source
        & $py -c 'import paramiko' 2>$null
        if ($LASTEXITCODE -ne 0) {
            Write-Host '[tunnel] installing paramiko for the current python...'
            & $py -m pip install --quiet --user paramiko
        }
        Start-Logged $py $root @((Join-Path $root 'scripts\marzban_tunnel.py')) (Join-Path $logs 'tunnel.log')
        Write-Host '[tunnel] starting on 127.0.0.1:18000'
        Start-Sleep -Seconds 5
    }
}

# 2) panel
if (Test-PortBusy $PanelPort) {
    Write-Host "[panel] port $PanelPort already in use - skipping"
} else {
    $panelPy = Join-Path $root 'falconvpn_admin\.venv\Scripts\python.exe'
    Start-Logged $panelPy (Join-Path $root 'falconvpn_admin') @('manage.py', 'runserver', "127.0.0.1:$PanelPort", '--noreload') (Join-Path $logs 'panel.log')
    Write-Host "[panel] starting on http://127.0.0.1:$PanelPort/falcon/login/"
    Start-Sleep -Seconds 5
}

# 3) bot
$lock = Join-Path $root 'falconvpn_bot\.bot.lock'
if (Test-Path $lock) { Remove-Item $lock -Force }
$botPy = Join-Path $root 'falconvpn_bot\.venv\Scripts\python.exe'
Start-Logged $botPy (Join-Path $root 'falconvpn_bot') @('main.py') (Join-Path $logs 'bot.log')
Write-Host '[bot] starting (test token) - log: logs\bot.log'
Start-Sleep -Seconds 6

# 4) summary
Write-Host ''
Write-Host '--- status ---'
foreach ($pair in @(@('panel', $PanelPort), @('tunnel', 18000))) {
    $up = Test-PortBusy $pair[1]
    Write-Host ("{0,-7} {1}" -f $pair[0], $(if ($up) { 'UP' } else { 'DOWN' }))
}
if (Test-Path (Join-Path $logs 'bot.log')) {
    Get-Content (Join-Path $logs 'bot.log') -Tail 3 -Encoding UTF8
}
