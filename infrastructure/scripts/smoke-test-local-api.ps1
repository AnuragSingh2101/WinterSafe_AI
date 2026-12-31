# WinterSafe AI — Local Floci Lambda Smoke Test (Phase 6C.8)
# Endpoint: http://localhost:4566 ONLY (never communicates with real AWS)

$ErrorActionPreference = "Stop"

$Endpoint     = "http://localhost:4566"
$Region       = "us-east-1"
$FunctionName = "wintersafe-api"
$City         = "New Delhi"

$AwsCmd = Get-Command aws -ErrorAction SilentlyContinue
$AwsExe = if ($AwsCmd) { $AwsCmd.Source } else { "C:\Users\hp\AppData\Local\Programs\Amazon\AWSCLIV2\aws.exe" }
if (-not (Test-Path $AwsExe)) {
    throw "AWS CLI not found at $AwsExe"
}

$env:AWS_ACCESS_KEY_ID     = "test"
$env:AWS_SECRET_ACCESS_KEY = "test"
$env:AWS_DEFAULT_REGION    = $Region

Write-Host "==> Retrieving Function URL for '$FunctionName' from Floci..."
$BaseUrl = (& $AwsExe --endpoint-url $Endpoint --region $Region lambda get-function-url-config --function-name $FunctionName --query "FunctionUrl" --output text).Trim().TrimEnd("/")
if ($LASTEXITCODE -ne 0 -or -not $BaseUrl) {
    throw "Failed to retrieve Lambda Function URL from Floci at $Endpoint"
}
Write-Host "    Function URL: $BaseUrl"

$Results = @()
$Failures = 0

function Invoke-SmokeCheck {
    param(
        [string]$Name,
        [string]$Method,
        [string]$Path,
        [string]$BodyJson = $null
    )
    $Url = "${BaseUrl}${Path}"
    $Sw = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        $Params = @{
            Uri         = $Url
            Method      = $Method
            TimeoutSec  = 25
            ErrorAction = "Stop"
        }
        if ($BodyJson) {
            $Params["ContentType"] = "application/json"
            $Params["Body"] = $BodyJson
        }
        $Resp = Invoke-WebRequest @Params -UseBasicParsing
        $Sw.Stop()
        $HasReqId = [bool]$Resp.Headers["X-Request-ID"]
        $script:Results += [PSCustomObject]@{
            Check     = $Name
            Status    = $Resp.StatusCode
            LatencyMs = [math]::Round($Sw.Elapsed.TotalMilliseconds, 1)
            RequestId = $HasReqId
            Result    = "PASS"
        }
    } catch {
        $Sw.Stop()
        $script:Failures++
        $script:Results += [PSCustomObject]@{
            Check     = $Name
            Status    = "ERR"
            LatencyMs = [math]::Round($Sw.Elapsed.TotalMilliseconds, 1)
            RequestId = $false
            Result    = "FAIL: $($_.Exception.Message)"
        }
    }
}

$EncodedCity = [System.Uri]::EscapeDataString($City)
Invoke-SmokeCheck -Name "Health (1)" -Method "GET" -Path "/api/v1/health"
Invoke-SmokeCheck -Name "Health (2)" -Method "GET" -Path "/api/v1/health"
Invoke-SmokeCheck -Name "Health (3)" -Method "GET" -Path "/api/v1/health"
Invoke-SmokeCheck -Name "Root"       -Method "GET" -Path "/"
Invoke-SmokeCheck -Name "AirQuality" -Method "GET" -Path "/api/v1/air-quality?city=$EncodedCity"
Invoke-SmokeCheck -Name "Weather"    -Method "GET" -Path "/api/v1/weather?city=$EncodedCity"
Invoke-SmokeCheck -Name "Recommend"  -Method "GET" -Path "/api/v1/recommendations?city=$EncodedCity&activity=general"
Invoke-SmokeCheck -Name "Assistant"  -Method "POST" -Path "/api/v1/assistant" -BodyJson '{"question":"Is it safe to walk outside?","activity":"general"}'

$Results | Format-Table -AutoSize

$Passed = ($Results | Where-Object { $_.Result -eq "PASS" }).Count
Write-Host "Summary: $Passed passed, $Failures failed."
if ($Failures -gt 0) {
    exit 1
}
