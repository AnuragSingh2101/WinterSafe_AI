# WinterSafe AI — Safe Local Floci Shutdown (preserves volumes & unrelated containers)
param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"

. (Join-Path $PSScriptRoot "local-env.ps1")

if (-not $Force) {
    $Confirm = Read-Host "Stop Floci container '$script:WinterSafeFlociName'? (y/N)"
    if ($Confirm -notin @("y", "Y", "yes", "YES")) {
        Write-Host "Cancelled."
        exit 0
    }
}

$State = & docker inspect -f "{{.State.Status}}" $script:WinterSafeFlociName 2>$null
if ($LASTEXITCODE -ne 0 -or -not $State) {
    Write-Host "Container '$script:WinterSafeFlociName' not found. Nothing to stop."
    exit 0
}

if ($State.Trim() -eq "running") {
    & docker stop $script:WinterSafeFlociName | Out-Null
    Write-Host "Stopped '$script:WinterSafeFlociName'. Persistent volumes preserved." -ForegroundColor Green
} else {
    Write-Host "Container '$script:WinterSafeFlociName' is already stopped ($($State.Trim()))."
}
