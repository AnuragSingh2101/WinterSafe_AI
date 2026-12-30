# WinterSafe AI — Lambda Packaging Script (Floci / AWS Lambda)
# Targets: Python 3.12 (cp312), Linux x86_64 (manylinux2014_x86_64)
# Handler: lambda_function.lambda_handler
# Output:  infrastructure/artifacts/wintersafe-lambda.zip

$ErrorActionPreference = "Stop"

$ScriptDir    = Split-Path -Parent $MyInvocation.MyCommand.Path
$InfraDir     = Split-Path -Parent $ScriptDir
$RepoRoot     = Split-Path -Parent $InfraDir
$BackendDir   = Join-Path $RepoRoot "backend"
$ReqFile      = Join-Path $BackendDir "requirements-prod.txt"
$ArtifactDir  = Join-Path $InfraDir "artifacts"
$ZipPath      = Join-Path $ArtifactDir "wintersafe-lambda.zip"
$CandidateZip = Join-Path $ArtifactDir ("wintersafe-lambda.candidate-" + [guid]::NewGuid().ToString("N") + ".zip")
$BuildDir     = Join-Path $env:TEMP ("wintersafe-lambda-build-" + [guid]::NewGuid().ToString("N"))

# Prefer isolated backend/.venv interpreter to avoid global package conflicts
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
if (Test-Path $VenvPython) {
    $PythonExe = $VenvPython
} else {
    Write-Warning "backend/.venv not found; falling back to global python."
    $PythonExe = "python"
}

try {
    if (-not (Test-Path $ReqFile)) {
        throw "Missing production requirements file: $ReqFile"
    }

    New-Item -ItemType Directory -Path $ArtifactDir -Force | Out-Null
    New-Item -ItemType Directory -Path $BuildDir -Force | Out-Null

    Write-Host "==> Using interpreter: $PythonExe"
    Write-Host "==> Installing Linux x86_64 CPython 3.12 production dependencies..."
    & $PythonExe -m pip install `
        --target $BuildDir `
        --platform manylinux2014_x86_64 `
        --implementation cp `
        --python-version 3.12 `
        --abi cp312 `
        --only-binary=:all: `
        --upgrade `
        -r $ReqFile

    if ($LASTEXITCODE -ne 0) {
        throw "pip install failed with exit code $LASTEXITCODE"
    }

    Write-Host "==> Copying lambda_function.py and app/..."
    Copy-Item (Join-Path $BackendDir "lambda_function.py") -Destination $BuildDir
    Copy-Item (Join-Path $BackendDir "app") -Destination (Join-Path $BuildDir "app") -Recurse

    Write-Host "==> Cleaning caches and accidental .env files..."
    Get-ChildItem -Path $BuildDir -Recurse -Force -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force
    Get-ChildItem -Path $BuildDir -Recurse -Force -File | Where-Object {
        $_.Name -eq ".env" -or $_.Name -like ".env.*" -or $_.Extension -eq ".pyc"
    } | Remove-Item -Force

    Write-Host "==> Creating candidate archive..."
    Compress-Archive -Path (Join-Path $BuildDir "*") -DestinationPath $CandidateZip -Force

    Write-Host "==> Validating candidate archive..."
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $Zip = [System.IO.Compression.ZipFile]::OpenRead($CandidateZip)
    $Offenders = [System.Collections.Generic.List[string]]::new()
    try {
        $NormEntries = $Zip.Entries | ForEach-Object { ($_.FullName -replace '\\', '/') }

        # Required entries
        if ($NormEntries -notcontains "lambda_function.py") {
            throw "Validation failed: lambda_function.py missing from ZIP root."
        }
        if ($NormEntries -notcontains "app/main.py") {
            throw "Validation failed: app/main.py missing from ZIP."
        }
        if (-not ($NormEntries | Where-Object { $_ -like "fastapi/*" })) {
            throw "Validation failed: fastapi/ missing from ZIP."
        }
        if (-not ($NormEntries | Where-Object { $_ -like "mangum/*" })) {
            throw "Validation failed: mangum/ missing from ZIP."
        }

        # Strict exclusion rules (allows legitimate bundled files like anyio/pytest_plugin.py)
        foreach ($entry in $NormEntries) {
            $isUnsafe   = ($entry.StartsWith("/") -or $entry -match '(^|/)\.\.(/|$)')
            $isEnvFile  = ($entry -match '(^|/)\.env($|\.)')
            $isDevPkg   = ($entry -match '^(pytest|_pytest|pytest_asyncio|pip_audit)($|[/-]|\.)' -or
                           $entry -match '^(pytest|pytest_asyncio|pip_audit)-[^/]+\.dist-info/')
            $isAppTest  = ($entry -match '^(tests|app/tests)/')
            $isVenvGit  = ($entry -match '(^|/)(\.venv|venv|\.git)/')
            $isCache    = ($entry -match '(^|/)__pycache__/' -or $entry -match '\.pyc$')
            $isWinBin   = ($entry -match '\.(pyd|dll|exe)$')

            if ($isUnsafe -or $isEnvFile -or $isDevPkg -or $isAppTest -or $isVenvGit -or $isCache -or $isWinBin) {
                $Offenders.Add($entry)
            }
        }

        if ($Offenders.Count -gt 0) {
            Write-Host "Offending archive entries:" -ForegroundColor Red
            $Offenders | ForEach-Object { Write-Host "  - $_" -ForegroundColor Red }
            throw "Validation failed: $($Offenders.Count) excluded/unsafe entry(s) found."
        }

        $UncompressedBytes = ($Zip.Entries | Measure-Object -Property Length -Sum).Sum
    } finally {
        $Zip.Dispose()
    }

    # Promote validated candidate archive to final artifact
    Move-Item -Path $CandidateZip -Destination $ZipPath -Force

    $CompressedMB   = [math]::Round((Get-Item $ZipPath).Length / 1MB, 2)
    $UncompressedMB = [math]::Round($UncompressedBytes / 1MB, 2)
    Write-Host "==> Validation PASSED. Artifact promoted:" -ForegroundColor Green
    Write-Host "    Archive:      $ZipPath"
    Write-Host "    Compressed:   $CompressedMB MB"
    Write-Host "    Uncompressed: $UncompressedMB MB"
} finally {
    if (Test-Path $CandidateZip) { Remove-Item -Force $CandidateZip }
    if (Test-Path $BuildDir) { Remove-Item -Recurse -Force $BuildDir }
}
