# WinterSafe AI â€” Local Floci Lambda Deployment Script (Prepared for Phase 6C.5)
# Endpoint: http://localhost:4566 ONLY (never communicates with real AWS)

$ErrorActionPreference = "Stop"

$ScriptDir    = Split-Path -Parent $MyInvocation.MyCommand.Path
$InfraDir     = Split-Path -Parent $ScriptDir
$ZipPath      = Join-Path $InfraDir "artifacts\wintersafe-lambda.zip"
$ChecksumPath = Join-Path $InfraDir "artifacts\wintersafe-lambda-checksum.txt"
$Endpoint     = "http://localhost:4566"
$Region       = "us-east-1"
$FunctionName = "wintersafe-api"
$RoleName     = "WinterSafeLambdaRole"

# Locate AWS CLI even if terminal PATH is outdated
$AwsCmd = Get-Command aws -ErrorAction SilentlyContinue
$AwsExe = if ($AwsCmd) { $AwsCmd.Source } else { "C:\Users\hp\AppData\Local\Programs\Amazon\AWSCLIV2\aws.exe" }
if (-not (Test-Path $AwsExe)) {
    throw "AWS CLI not found at $AwsExe"
}

# === ARTIFACT SAFETY CHECKS ===
Write-Host "==> Performing artifact safety checks..."

if (-not (Test-Path $ZipPath)) {
    throw "Deployment package not found: $ZipPath. Run package-lambda-docker.ps1 first."
}

if (-not (Test-Path $ChecksumPath)) {
    throw "Checksum file not found: $ChecksumPath. Refusing to deploy an unverified artifact. Run package-lambda-docker.ps1 first."
}

$StoredChecksum = (Get-Content -Path $ChecksumPath -Raw).Trim()
if (-not $StoredChecksum) {
    throw "Checksum file is empty: $ChecksumPath. Run package-lambda-docker.ps1 first."
}

$ActualChecksum = (Get-FileHash -Path $ZipPath -Algorithm SHA256).Hash
if ($StoredChecksum -ne $ActualChecksum) {
    throw "Artifact checksum mismatch! Stored: $StoredChecksum, Actual: $ActualChecksum. Refusing to deploy stale or modified artifact."
}
Write-Host "    Artifact checksum verified: $ActualChecksum"

# Scope dummy credentials strictly to this process
$env:AWS_ACCESS_KEY_ID     = "test"
$env:AWS_SECRET_ACCESS_KEY = "test"
$env:AWS_DEFAULT_REGION    = $Region

Write-Host "==> Verifying Floci IAM role '$RoleName'..."
$RoleArn = & $AwsExe --endpoint-url $Endpoint --region $Region iam get-role --role-name $RoleName --query "Role.Arn" --output text
if ($LASTEXITCODE -ne 0 -or -not $RoleArn) {
    throw "IAM role '$RoleName' not found in Floci at $Endpoint"
}
Write-Host "    Role ARN: $RoleArn"

# Check if function already exists
Write-Host "==> Checking existing Lambda functions..."

$FunctionList = & $AwsExe --endpoint-url $Endpoint --region $Region lambda list-functions --output json

if ($LASTEXITCODE -ne 0) {
    throw "Unable to list Lambda functions."
}

$FunctionData = ($FunctionList -join "`n") | ConvertFrom-Json

$Exists = @(
    $FunctionData.Functions |
    Where-Object { $_.FunctionName -eq $FunctionName }
).Count -gt 0

Write-Host "    Existing function: $Exists"

$ZipFileUri = "fileb://$ZipPath"

if (-not $Exists) {
    Write-Host "==> Creating Lambda function '$FunctionName'..."
    & $AwsExe --endpoint-url $Endpoint --region $Region lambda create-function `
        --function-name $FunctionName `
        --runtime python3.12 `
        --architectures x86_64 `
        --handler lambda_function.lambda_handler `
        --role $RoleArn `
        --memory-size 512 `
        --timeout 30 `
        --zip-file $ZipFileUri `
        --environment "Variables={ENVIRONMENT=production,DEBUG=False,CORS_ORIGINS=http://localhost:5173}"
    if ($LASTEXITCODE -ne 0) { throw "lambda create-function failed." }
} else {
    Write-Host "==> Updating Lambda function code '$FunctionName'..."
    & $AwsExe --endpoint-url $Endpoint --region $Region lambda update-function-code `
        --function-name $FunctionName `
        --zip-file $ZipFileUri
    if ($LASTEXITCODE -ne 0) { throw "lambda update-function-code failed." }

    Write-Host "==> Updating Lambda function configuration '$FunctionName'..."
    & $AwsExe --endpoint-url $Endpoint --region $Region lambda update-function-configuration `
        --function-name $FunctionName `
        --runtime python3.12 `
        --handler lambda_function.lambda_handler `
        --role $RoleArn `
        --memory-size 512 `
        --timeout 30 `
        --environment "Variables={ENVIRONMENT=production,DEBUG=False,CORS_ORIGINS=http://localhost:5173}"
    if ($LASTEXITCODE -ne 0) { throw "lambda update-function-configuration failed." }
}

Write-Host "==> Local Lambda deployment complete: $FunctionName"

