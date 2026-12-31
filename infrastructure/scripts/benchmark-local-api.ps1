# WinterSafe AI — Lightweight Sequential API Benchmark (Phase 7B)
$ErrorActionPreference = "Stop"

. (Join-Path $PSScriptRoot "local-env.ps1")
Set-WinterSafeLocalAwsEnv

$AwsExe = Get-WinterSafeAwsExe
$BaseUrl = (& $AwsExe --endpoint-url $script:WinterSafeEndpoint --region $script:WinterSafeRegion `
    lambda get-function-url-config --function-name $script:WinterSafeFunctionName `
    --query "FunctionUrl" --output text).Trim().TrimEnd("/")

if ($LASTEXITCODE -ne 0 -or -not $BaseUrl) {
    throw "Could not retrieve Lambda Function URL from Floci."
}

function Measure-Endpoint {
    param([string]$Label, [string]$Path, [int]$Count = 3)
    $Times = @()
    $Ok = 0; $Fail = 0
    for ($i = 1; $i -le $Count; $i++) {
        $Sw = [System.Diagnostics.Stopwatch]::StartNew()
        try {
            Invoke-WebRequest -Uri "${BaseUrl}${Path}" -TimeoutSec 25 -UseBasicParsing | Out-Null
            $Sw.Stop()
            $Times += $Sw.Elapsed.TotalMilliseconds
            $Ok++
        } catch {
            $Sw.Stop()
            $Fail++
        }
    }
    $Sorted = $Times | Sort-Object
    $Min = if ($Sorted.Count) { [math]::Round($Sorted[0], 1) } else { 0 }
    $Max = if ($Sorted.Count) { [math]::Round($Sorted[-1], 1) } else { 0 }
    $Avg = if ($Sorted.Count) { [math]::Round(($Sorted | Measure-Object -Average).Average, 1) } else { 0 }
    $Med = if ($Sorted.Count) { [math]::Round($Sorted[[int]($Sorted.Count / 2)], 1) } else { 0 }
    [PSCustomObject]@{
        Endpoint = $Label
        OK       = $Ok
        Fail     = $Fail
        MinMs    = $Min
        MedianMs = $Med
        AvgMs    = $Avg
        MaxMs    = $Max
    }
}

$Rows = @(
    (Measure-Endpoint -Label "Health" -Path "/api/v1/health" -Count 5),
    (Measure-Endpoint -Label "Root"   -Path "/"              -Count 3)
)
$Rows | Format-Table -AutoSize
