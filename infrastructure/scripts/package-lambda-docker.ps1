# WinterSafe AI — Docker-Based Lambda Packaging Script (PowerShell 5.1)
# Target: Linux Python 3.12 (linux/amd64) via public.ecr.aws/lambda/python:3.12
# Output:
#   infrastructure/artifacts/wintersafe-lambda.zip
#   infrastructure/artifacts/wintersafe-lambda-checksum.txt

$ErrorActionPreference = "Stop"

$ScriptDir    = Split-Path -Parent $MyInvocation.MyCommand.Path
$InfraDir     = Split-Path -Parent $ScriptDir
$RepoRoot     = Split-Path -Parent $InfraDir
$BackendDir   = Join-Path $RepoRoot "backend"
$EventsDir    = Join-Path $InfraDir "events"
$ReqFile      = Join-Path $BackendDir "requirements-prod.txt"
$BuildSh      = Join-Path $ScriptDir "build-lambda.sh"
$ValidatePy   = Join-Path $ScriptDir "validate-lambda.py"
$HealthEvent  = Join-Path $EventsDir "health-event.json"
$ArtifactDir  = Join-Path $InfraDir "artifacts"
$ZipPath      = Join-Path $ArtifactDir "wintersafe-lambda.zip"
$ChecksumPath = Join-Path $ArtifactDir "wintersafe-lambda-checksum.txt"
$CandidateZip = Join-Path $ArtifactDir ("wintersafe-lambda.candidate-" + [guid]::NewGuid().ToString("N") + ".zip")
$Image        = "public.ecr.aws/lambda/python:3.12"
$ContainerId  = $null

Write-Host "==> WinterSafe AI Docker-Based Lambda Packaging"
Write-Host "==> Image:  $Image"
Write-Host "==> Target: linux/amd64 (CPython 3.12)"

# Verify required host files exist
foreach ($Required in @($ReqFile, $BuildSh, $ValidatePy, $HealthEvent)) {
    if (-not (Test-Path $Required)) {
        throw "Missing required file: $Required"
    }
}

# Verify Docker CLI is available
$DockerCommand = Get-Command docker -ErrorAction SilentlyContinue
if (-not $DockerCommand) {
    throw "Docker CLI not found in PATH."
}

# Verify Docker daemon is running using $LASTEXITCODE
& docker info --format "{{.ServerVersion}}" | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Docker daemon is not running or accessible. Start Docker Desktop."
}
Write-Host "==> Docker availability check PASSED" -ForegroundColor Green

# Ensure build-lambda.sh uses LF line endings for Linux bash
$BuildShText = [System.IO.File]::ReadAllText($BuildSh)
if ($BuildShText.Contains("`r`n")) {
    Write-Host "==> Converting build-lambda.sh line endings to LF..."
    $BuildShText = $BuildShText.Replace("`r`n", "`n")
    [System.IO.File]::WriteAllText($BuildSh, $BuildShText, (New-Object System.Text.UTF8Encoding($false)))
}

New-Item -ItemType Directory -Path $ArtifactDir -Force | Out-Null

try {
    $CreateArgs = @(
        "create",
        "--platform", "linux/amd64",
        "--entrypoint", "/bin/bash",
        "-v", "${BackendDir}:/src/backend:ro",
        "-v", "${ScriptDir}:/src/scripts:ro",
        "-v", "${EventsDir}:/src/events:ro",
        $Image,
        "/src/scripts/build-lambda.sh"
    )

    Write-Host "==> Creating temporary build container..."
    $CreateOut = & docker @CreateArgs
    if ($LASTEXITCODE -ne 0) {
        throw "docker create failed with exit code $LASTEXITCODE"
    }
    $ContainerId = ($CreateOut | Select-Object -Last 1).ToString().Trim()
    if (-not $ContainerId) {
        throw "docker create did not return a container ID."
    }
    Write-Host "    Container ID: $ContainerId"

    Write-Host "==> Running build, validation, and runtime verification inside container..."
    & docker start -a $ContainerId
    if ($LASTEXITCODE -ne 0) {
        throw "Container build/validation failed with exit code $LASTEXITCODE"
    }

    Write-Host "==> Copying validated candidate ZIP from container..."
    $CopySource = "${ContainerId}:/tmp/wintersafe-lambda.zip"
    & docker cp $CopySource $CandidateZip
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $CandidateZip)) {
        throw "docker cp failed to extract $CopySource"
    }

    $CandidateSize = (Get-Item $CandidateZip).Length
    if ($CandidateSize -le 0) {
        throw "Extracted candidate ZIP is empty."
    }

    # Compute SHA256 before promotion
    $ActualChecksum = (Get-FileHash -Path $CandidateZip -Algorithm SHA256).Hash

    # Promote validated candidate archive to final artifact
    Move-Item -Path $CandidateZip -Destination $ZipPath -Force
    Set-Content -Path $ChecksumPath -Value $ActualChecksum -Encoding ascii

    $CompressedMB = [math]::Round((Get-Item $ZipPath).Length / 1MB, 2)
    Write-Host "==> Packaging and verification PASSED." -ForegroundColor Green
    Write-Host "    Archive:    $ZipPath"
    Write-Host "    Size:       $CandidateSize bytes ($CompressedMB MB)"
    Write-Host "    SHA256:     $ActualChecksum"
    Write-Host "    Checksum:   $ChecksumPath"
} finally {
    if ($ContainerId) {
        Write-Host "==> Cleaning up temporary build container..."
        & docker rm -f $ContainerId | Out-Null
    }
    if (Test-Path $CandidateZip) {
        Remove-Item -Path $CandidateZip -Force -ErrorAction SilentlyContinue
    }
}
