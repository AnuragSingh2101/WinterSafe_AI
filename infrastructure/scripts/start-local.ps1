# WinterSafe AI — One-Command Local Serverless Startup (Phase 6C.9)
param(
    [switch]$SkipFrontend,
    [switch]$ForceRebuild,
    [switch]$RunSmokeTests
)

$ErrorActionPreference = "Stop"

. (Join-Path $PSScriptRoot "local-env.ps1")
Set-WinterSafeLocalAwsEnv

$RepoRoot     = Get-WinterSafeRepoRoot
$InfraDir     = Join-Path $RepoRoot "infrastructure"
$ArtifactDir  = Join-Path $InfraDir "artifacts"
$ZipPath      = Join-Path $ArtifactDir "wintersafe-lambda.zip"
$ChecksumPath = Join-Path $ArtifactDir "wintersafe-lambda-checksum.txt"
$EnvLocalPath = Join-Path $RepoRoot "frontend\.env.local"

Write-Host "==> [1/6] Initializing local infrastructure..."
& (Join-Path $PSScriptRoot "init-local-infra.ps1")

Write-Host "==> [2/6] Checking Lambda artifact..."
if ($ForceRebuild -or -not (Test-Path $ZipPath) -or -not (Test-Path $ChecksumPath)) {
    & (Join-Path $PSScriptRoot "package-lambda-docker.ps1")
} else {
    $Stored = (Get-Content -Path $ChecksumPath -Raw).Trim()
    $Actual = (Get-FileHash -Path $ZipPath -Algorithm SHA256).Hash
    if ($Stored -ne $Actual) {
        Write-Warning "Artifact checksum mismatch; rebuilding..."
        & (Join-Path $PSScriptRoot "package-lambda-docker.ps1")
    } else {
        Write-Host "    Artifact verified (SHA256: $Actual)." -ForegroundColor Green
    }
}

Write-Host "==> [3/6] Deploying Lambda function..."
& (Join-Path $PSScriptRoot "deploy-local-lambda.ps1")

Write-Host "==> [4/6] Configuring Function URL and verifying DNS..."
$FunctionUrl = (& (Join-Path $PSScriptRoot "configure-local-url.ps1") | Select-Object -Last 1).ToString().Trim()

Write-Host "==> [5/6] Synchronizing frontend/.env.local (VITE_API_BASE only)..."
$Lines = @()
if (Test-Path $EnvLocalPath) {
    $Lines = Get-Content -Path $EnvLocalPath
}
$Updated = $false
$NewLines = foreach ($line in $Lines) {
    if ($line -match '^\s*VITE_API_BASE\s*=') {
        $Updated = $true
        "VITE_API_BASE=$FunctionUrl"
    } else {
        $line
    }
}
if (-not $Updated) {
    $NewLines = @($NewLines) + "VITE_API_BASE=$FunctionUrl"
}
Set-Content -Path $EnvLocalPath -Value $NewLines -Encoding utf8
Write-Host "    Updated VITE_API_BASE=$FunctionUrl in frontend/.env.local"

if ($RunSmokeTests) {
    Write-Host "==> [6/6] Running live smoke tests..."
    & (Join-Path $PSScriptRoot "smoke-test-local-api.ps1")
} else {
    Write-Host "==> [6/6] Smoke tests skipped (use -RunSmokeTests to enable)."
}

Write-Host ""
Write-Host "WinterSafe AI backend ready at: $FunctionUrl" -ForegroundColor Green
if (-not $SkipFrontend) {
    Write-Host "Starting frontend dev server on http://localhost:$script:WinterSafeFrontendPort ..."
    Push-Location (Join-Path $RepoRoot "frontend")
    try {
        npm run dev
    } finally {
        Pop-Location
    }
}
