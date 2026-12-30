# WinterSafe AI - AWS Lambda Packaging Script (Windows PowerShell)
# Targets: Python 3.12, Linux x86_64, Handler: lambda_function.lambda_handler
# Usage:   .\backend\build_lambda.ps1

$ErrorActionPreference = "Stop"

$BackendDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot   = Split-Path -Parent $BackendDir
$BuildDir   = Join-Path $BackendDir ".lambda_build"
$ZipPath    = Join-Path $RepoRoot "wintersafe-lambda.zip"
$ReqFile    = Join-Path $BackendDir "requirements-prod.txt"

Write-Host "==> Cleaning previous build artifacts..."
if (Test-Path $BuildDir) { Remove-Item -Recurse -Force $BuildDir }
if (Test-Path $ZipPath)  { Remove-Item -Force $ZipPath }
New-Item -ItemType Directory -Path $BuildDir | Out-Null

Write-Host "==> Installing Linux x86_64 Python 3.12 production dependencies..."
python -m pip install `
    --target $BuildDir `
    --platform manylinux2014_x86_64 `
    --implementation cp `
    --python-version 3.12 `
    --only-binary=:all: `
    --upgrade `
    -r $ReqFile

if ($LASTEXITCODE -ne 0) {
    throw "pip install failed with exit code $LASTEXITCODE"
}

Write-Host "==> Copying lambda_function.py and app/..."
Copy-Item (Join-Path $BackendDir "lambda_function.py") -Destination $BuildDir
Copy-Item (Join-Path $BackendDir "app") -Destination (Join-Path $BuildDir "app") -Recurse

# Remove any caches or accidental .env files from the build directory
Get-ChildItem -Path $BuildDir -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force
Get-ChildItem -Path $BuildDir -Recurse -File -Include "*.pyc", ".env", ".env.*" | Remove-Item -Force

Write-Host "==> Creating ZIP archive: $ZipPath"
Compress-Archive -Path (Join-Path $BuildDir "*") -DestinationPath $ZipPath -Force

# Validate archive root contains lambda_function.py and app/main.py
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Zip = [System.IO.Compression.ZipFile]::OpenRead($ZipPath)
try {
    $Entries = $Zip.Entries | Select-Object -ExpandProperty FullName
    if ($Entries -notcontains "lambda_function.py") {
        throw "Validation failed: lambda_function.py missing from ZIP root."
    }
    if (-not ($Entries | Where-Object { $_ -like "app/main.py" -or $_ -like "app\main.py" })) {
        throw "Validation failed: app/main.py missing from ZIP."
    }
    if ($Entries | Where-Object { $_ -like "*.env" -or $_ -like "*tests/*" -or $_ -like "*pytest*" }) {
        throw "Validation failed: sensitive or dev/test files found inside ZIP."
    }
    $UncompressedMB = [math]::Round((($Zip.Entries | Measure-Object -Property Length -Sum).Sum) / 1MB, 2)
} finally {
    $Zip.Dispose()
}

$CompressedMB = [math]::Round((Get-Item $ZipPath).Length / 1MB, 2)
Write-Host "==> Package created successfully:"
Write-Host "    Path:         $ZipPath"
Write-Host "    Compressed:   $CompressedMB MB"
Write-Host "    Uncompressed: $UncompressedMB MB"
Write-Host "==> Clean up temporary build folder..."
Remove-Item -Recurse -Force $BuildDir
