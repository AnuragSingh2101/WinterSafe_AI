# WinterSafe AI — Local Floci Lambda Invocation Test (Prepared for Phase 6C.5)

$ErrorActionPreference = "Stop"

$ScriptDir    = Split-Path -Parent $MyInvocation.MyCommand.Path
$InfraDir     = Split-Path -Parent $ScriptDir
$EventPath    = Join-Path $InfraDir "events\health-event.json"
$OutPath      = Join-Path $env:TEMP "wintersafe-lambda-response.json"
$Endpoint     = "http://localhost:4566"
$Region       = "us-east-1"
$FunctionName = "wintersafe-api"

$AwsCmd = Get-Command aws -ErrorAction SilentlyContinue
$AwsExe = if ($AwsCmd) { $AwsCmd.Source } else { "C:\Users\hp\AppData\Local\Programs\Amazon\AWSCLIV2\aws.exe" }
if (-not (Test-Path $AwsExe)) { throw "AWS CLI not found at $AwsExe" }

$env:AWS_ACCESS_KEY_ID     = "test"
$env:AWS_SECRET_ACCESS_KEY = "test"
$env:AWS_DEFAULT_REGION    = $Region

if (Test-Path $OutPath) { Remove-Item -Force $OutPath }

Write-Host "==> Invoking '$FunctionName' with $EventPath..."
$Meta = & $AwsExe --endpoint-url $Endpoint --region $Region lambda invoke `
    --function-name $FunctionName `
    --payload "fileb://$EventPath" `
    $OutPath | ConvertFrom-Json

if ($LASTEXITCODE -ne 0) { throw "lambda invoke failed." }
if ($Meta.FunctionError) {
    $ErrBody = Get-Content $OutPath -Raw
    throw "Lambda returned FunctionError ($($Meta.FunctionError)): $ErrBody"
}

$Response = Get-Content $OutPath -Raw | ConvertFrom-Json
Write-Host "    HTTP statusCode: $($Response.statusCode)"
Write-Host "    Body: $($Response.body)"

if ($Response.statusCode -ne 200) {
    throw "Expected HTTP 200, got $($Response.statusCode)"
}
Write-Host "==> Health check invocation PASSED."
