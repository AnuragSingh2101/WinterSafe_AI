# WinterSafe AI — Shared Local Floci Environment Helper (dot-source only)
# Scopes dummy AWS credentials and endpoint strictly to the current PowerShell process.

$script:WinterSafeEndpoint     = "http://localhost:4566"
$script:WinterSafeRegion       = "us-east-1"
$script:WinterSafeAccountId    = "000000000000"
$script:WinterSafeFunctionName = "wintersafe-api"
$script:WinterSafeRoleName     = "WinterSafeLambdaRole"
$script:WinterSafeFlociName    = "wintersafe-floci"
$script:WinterSafeFrontendPort = 5173
$script:WinterSafeCorsOrigin   = "http://localhost:5173"

function Set-WinterSafeLocalAwsEnv {
    $env:AWS_ENDPOINT_URL             = $script:WinterSafeEndpoint
    $env:AWS_DEFAULT_REGION           = $script:WinterSafeRegion
    $env:AWS_ACCESS_KEY_ID            = "test"
    $env:AWS_SECRET_ACCESS_KEY        = "test"
    $env:AWS_PAGER                    = ""
    $env:AWS_EC2_METADATA_DISABLED    = "true"
}

function Get-WinterSafeAwsExe {
    $cmd = Get-Command aws -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $fallback = "C:\Users\hp\AppData\Local\Programs\Amazon\AWSCLIV2\aws.exe"
    if (Test-Path $fallback) { return $fallback }
    throw "AWS CLI not found in PATH or at $fallback"
}

function Get-WinterSafeRepoRoot {
    $scriptDir = Split-Path -Parent $PSScriptRoot
    return Split-Path -Parent $scriptDir
}
