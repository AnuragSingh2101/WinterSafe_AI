# WinterSafe AI — Idempotent Local Infrastructure Initialization (Floci + IAM)
$ErrorActionPreference = "Stop"

. (Join-Path $PSScriptRoot "local-env.ps1")
Set-WinterSafeLocalAwsEnv

$RepoRoot    = Get-WinterSafeRepoRoot
$InfraDir    = Join-Path $RepoRoot "infrastructure"
$TrustPolicy = Join-Path $InfraDir "iam\lambda-trust-policy.json"
$AwsExe      = Get-WinterSafeAwsExe

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Docker CLI not found in PATH."
}
& docker info --format "{{.ServerVersion}}" | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Docker daemon is not running. Start Docker Desktop first."
}

Write-Host "==> Checking Floci container '$script:WinterSafeFlociName'..."
$ContainerState = (& docker inspect -f "{{.State.Status}}" $script:WinterSafeFlociName 2>$null)
if ($LASTEXITCODE -ne 0 -or -not $ContainerState) {
    throw "Floci container '$script:WinterSafeFlociName' not found. Start it with docker compose -f infrastructure/docker-compose.yml up -d"
}
if ($ContainerState.Trim() -ne "running") {
    Write-Host "==> Starting stopped Floci container..."
    & docker start $script:WinterSafeFlociName | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Failed to start $script:WinterSafeFlociName" }
}

Write-Host "==> Waiting for Floci readiness at $script:WinterSafeEndpoint..."
$Ready = $false
for ($i = 1; $i -le 15; $i++) {
    & $AwsExe --endpoint-url $script:WinterSafeEndpoint --region $script:WinterSafeRegion iam list-roles *> $null
    if ($LASTEXITCODE -eq 0) { $Ready = $true; break }
    Start-Sleep -Seconds 2
}
if (-not $Ready) { throw "Floci did not become ready in time at $script:WinterSafeEndpoint" }

Write-Host "==> Ensuring IAM role '$script:WinterSafeRoleName' exists..."
& $AwsExe --endpoint-url $script:WinterSafeEndpoint --region $script:WinterSafeRegion iam get-role --role-name $script:WinterSafeRoleName *> $null
if ($LASTEXITCODE -ne 0) {
    if (-not (Test-Path $TrustPolicy)) { throw "Missing trust policy: $TrustPolicy" }
    $PolicyUri = "file://$TrustPolicy"
    & $AwsExe --endpoint-url $script:WinterSafeEndpoint --region $script:WinterSafeRegion iam create-role `
        --role-name $script:WinterSafeRoleName `
        --assume-role-policy-document $PolicyUri | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Failed to create IAM role '$script:WinterSafeRoleName'" }

    & $AwsExe --endpoint-url $script:WinterSafeEndpoint --region $script:WinterSafeRegion iam attach-role-policy `
        --role-name $script:WinterSafeRoleName `
        --policy-arn "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole" | Out-Null
    Write-Host "    Created IAM role '$script:WinterSafeRoleName'." -ForegroundColor Green
} else {
    Write-Host "    IAM role '$script:WinterSafeRoleName' already exists." -ForegroundColor Green
}
