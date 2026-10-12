param(
    [string]$Python = '',
    [switch]$SkipPython,
    [switch]$SkipNative
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$taskRoot = Split-Path -Parent $PSScriptRoot
if (-not $Python) { $Python = '3.12' }
$taskEnvironment = Join-Path $taskRoot '.logs/d1-env'
if (-not $SkipPython) {
    if (-not (Test-Path -LiteralPath (Join-Path $taskEnvironment 'Scripts/python.exe'))) {
        uv venv --python $Python $taskEnvironment
        if ($LASTEXITCODE -ne 0) { throw 'D1 environment creation failed' }
    }
    uv pip sync (Join-Path $PSScriptRoot 'requirements.lock') --python (Join-Path $taskEnvironment 'Scripts/python.exe') --require-hashes
    if ($LASTEXITCODE -ne 0) { throw 'D1 dependency sync failed' }
}
if (-not $SkipNative) {
    $taskPin = Get-Content (Join-Path $PSScriptRoot 'native-runtime.json') -Raw | ConvertFrom-Json
    $taskNative = Join-Path $taskRoot '.logs/d1-native'
    New-Item -ItemType Directory -Force -Path $taskNative | Out-Null
    $taskArchive = Join-Path $taskNative 'shotcut-verified.zip'
    if (-not (Test-Path -LiteralPath $taskArchive)) {
        Invoke-WebRequest -Uri $taskPin.url -OutFile ($taskArchive + '.partial')
        if ((Get-FileHash -LiteralPath ($taskArchive + '.partial') -Algorithm SHA256).Hash.ToLowerInvariant() -ne $taskPin.sha256) {
            throw 'Native archive checksum mismatch; partial download retained for inspection'
        }
        Move-Item -LiteralPath ($taskArchive + '.partial') -Destination $taskArchive
    }
    if ((Get-FileHash -LiteralPath $taskArchive -Algorithm SHA256).Hash.ToLowerInvariant() -ne $taskPin.sha256) {
        throw 'Native archive checksum mismatch'
    }
    $taskExtracted = Join-Path $taskNative 'verified'
    if (-not (Test-Path -LiteralPath (Join-Path $taskExtracted 'Shotcut'))) {
        Expand-Archive -LiteralPath $taskArchive -DestinationPath $taskExtracted
    }
}
