# WinterSafe AI — Local Stack Status Check (Phase 6C.9)
$ErrorActionPreference = "Continue"

. (Join-Path $PSScriptRoot "local-env.ps1")
Set-WinterSafeLocalAwsEnv

$RepoRoot     = Get-WinterSafeRepoRoot
$ZipPath      = Join-Path $RepoRoot "infrastructure\artifacts\wintersafe-lambda.zip"
$ChecksumPath = Join-Path $RepoRoot "infrastructure\artifacts\wintersafe-lambda-checksum.txt"
$AwsExe       = Get-WinterSafeAwsExe

Write-Host "=== WinterSafe AI Local Status ==="
& docker info --format "Docker: running (v{{.ServerVersion}})" 2>$null
if ($LASTEXITCODE -ne 0) { Write-Host "Docker: NOT RUNNING" -ForegroundColor Red }

$FlociState = & docker inspect -f "{{.State.Status}}" $script:WinterSafeFlociName 2>$null
Write-Host "Floci ($script:WinterSafeFlociName): $(if ($FlociState) { $FlociState } else { 'NOT FOUND' })"

& $AwsExe --endpoint-url $script:WinterSafeEndpoint --region $script:WinterSafeRegion iam get-role --role-name $script:WinterSafeRoleName *> $null
Write-Host "IAM Role ($script:WinterSafeRoleName): $(if ($LASTEXITCODE -eq 0) { 'EXISTS' } else { 'MISSING' })"

& $AwsExe --endpoint-url $script:WinterSafeEndpoint --region $script:WinterSafeRegion lambda get-function --function-name $script:WinterSafeFunctionName *> $null
Write-Host "Lambda ($script:WinterSafeFunctionName): $(if ($LASTEXITCODE -eq 0) { 'DEPLOYED' } else { 'MISSING' })"

if ((Test-Path $ZipPath) -and (Test-Path $ChecksumPath)) {
    $Stored = (Get-Content -Path $ChecksumPath -Raw).Trim()
    $Actual = (Get-FileHash -Path $ZipPath -Algorithm SHA256).Hash
    Write-Host "Artifact SHA256: $(if ($Stored -eq $Actual) { 'VALID' } else { 'MISMATCH' })"
} else {
    Write-Host "Artifact: MISSING ZIP or CHECKSUM"
}

$FuncUrl = (& $AwsExe --endpoint-url $script:WinterSafeEndpoint --region $script:WinterSafeRegion lambda get-function-url-config --function-name $script:WinterSafeFunctionName --query "FunctionUrl" --output text 2>$null)
Write-Host "Function URL: $(if ($LASTEXITCODE -eq 0 -and $FuncUrl) { $FuncUrl.Trim() } else { 'MISSING' })"

& $AwsExe --endpoint-url $script:WinterSafeEndpoint --region $script:WinterSafeRegion logs describe-log-groups --log-group-name-prefix "/aws/lambda/$script:WinterSafeFunctionName" --query "logGroups[0].logGroupName" --output text 2>$null | Out-Null
Write-Host "CloudWatch Log Group: $(if ($LASTEXITCODE -eq 0) { 'CHECKED' } else { 'UNAVAILABLE' })"
