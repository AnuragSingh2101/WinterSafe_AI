# WinterSafe AI — Idempotent Lambda Function URL Configurator & DNS Check
$ErrorActionPreference = "Stop"

. (Join-Path $PSScriptRoot "local-env.ps1")
Set-WinterSafeLocalAwsEnv

$AwsExe = Get-WinterSafeAwsExe

$RawUrl = & $AwsExe --endpoint-url $script:WinterSafeEndpoint --region $script:WinterSafeRegion `
    lambda get-function-url-config --function-name $script:WinterSafeFunctionName `
    --query "FunctionUrl" --output text 2>$null

if ($LASTEXITCODE -ne 0 -or -not $RawUrl -or $RawUrl -eq "None") {
    Write-Host "==> Creating Function URL for '$script:WinterSafeFunctionName' (local AuthType NONE)..."
    $RawUrl = & $AwsExe --endpoint-url $script:WinterSafeEndpoint --region $script:WinterSafeRegion `
        lambda create-function-url-config --function-name $script:WinterSafeFunctionName `
        --auth-type NONE --query "FunctionUrl" --output text
    if ($LASTEXITCODE -ne 0 -or -not $RawUrl) {
        throw "Failed to create Lambda Function URL."
    }
}

$FunctionUrl = $RawUrl.Trim().TrimEnd("/")
Write-Host "==> Function URL: $FunctionUrl"

$Uri = [System.Uri]$FunctionUrl
$HostName = $Uri.Host
try {
    $Addrs = [System.Net.Dns]::GetHostAddresses($HostName) | ForEach-Object { $_.IPAddressToString }
    if ($Addrs -contains "127.0.0.1") {
        Write-Host "==> DNS OK: $HostName -> 127.0.0.1" -ForegroundColor Green
    } else {
        Write-Warning "DNS for $HostName resolved to: $($Addrs -join ', '). Expected 127.0.0.1."
        Write-Host "    Add to C:\Windows\System32\drivers\etc\hosts (as Administrator):"
        Write-Host "    127.0.0.1 $HostName"
    }
} catch {
    Write-Warning "DNS resolution failed for $HostName."
    Write-Host "    Add to C:\Windows\System32\drivers\etc\hosts (as Administrator):"
    Write-Host "    127.0.0.1 $HostName"
}

Write-Output $FunctionUrl
