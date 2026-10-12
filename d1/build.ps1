param([string]$Output = '', [string]$Work = '')
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
if (-not $Output) { $Output = Join-Path $taskRoot '.logs/d1-package' }
$taskPython = Join-Path $taskRoot '.logs/d1-env/Scripts/python.exe'
$taskWork = if ($Work) { $Work } else { Join-Path $taskRoot '.logs/d1-build' }
if (Test-Path -LiteralPath (Join-Path $Output 'NagiFlowD1')) { throw 'Use a new package output directory' }
$taskPreviousPath = $env:PATH
try {
    # Ambient Git/toolchain ICU DLLs are incompatible with Qt's Windows ICU API.
    # Resolve native dependencies from the pinned wheel and OS, not developer PATH.
    $env:PATH = Join-Path $env:SystemRoot 'System32'
    & $taskPython -m PyInstaller --clean --noconfirm --onedir --console --name NagiFlowD1 --distpath $Output --workpath $taskWork --specpath $taskWork --paths $PSScriptRoot --add-data "$(Join-Path $PSScriptRoot 'nagiflow_d1/Main.qml');nagiflow_d1" --add-data "$(Join-Path $PSScriptRoot 'nagiflow_d1/ui');nagiflow_d1/ui" (Join-Path $PSScriptRoot 'entry.py')
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed' }
    $taskWorkerBuild = Join-Path $taskWork 'native-worker-build'
    $taskWorkerDist = Join-Path $taskWork 'native-worker-dist'
    & $taskPython -m PyInstaller --clean --noconfirm --onedir --console --name NagiFlowNativeWorker --distpath $taskWorkerDist --workpath $taskWorkerBuild --specpath $taskWorkerBuild --paths $PSScriptRoot (Join-Path $PSScriptRoot 'native_entry.py')
    if ($LASTEXITCODE -ne 0) { throw 'Native worker build failed' }
} finally {
    $env:PATH = $taskPreviousPath
}
Copy-Item -LiteralPath (Join-Path $taskWorkerDist 'NagiFlowNativeWorker') -Destination (Join-Path $Output 'NagiFlowD1/native-worker') -Recurse
$taskWorkerQt = @(Get-ChildItem -LiteralPath (Join-Path $Output 'NagiFlowD1/native-worker') -Filter 'Qt6*.dll' -Recurse)
if ($taskWorkerQt.Count -ne 0) { throw 'Native worker must not bundle PySide6 Qt DLLs' }
$taskNative = Join-Path $taskRoot '.logs/d1-native/verified/Shotcut'
if (-not (Test-Path -LiteralPath (Join-Path $taskNative 'melt.exe'))) { throw 'Run setup.ps1 first' }
$taskNativeTarget = Join-Path $Output 'NagiFlowD1/native'
New-Item -ItemType Directory -Path $taskNativeTarget | Out-Null
Copy-Item -LiteralPath $taskNative -Destination $taskNativeTarget -Recurse
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'native-runtime.json') -Destination (Join-Path $Output 'NagiFlowD1')
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'launch-demo.ps1') -Destination (Join-Path $Output 'NagiFlowD1')
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'Open NagiFlow.vbs') -Destination (Join-Path $Output 'NagiFlowD1')
