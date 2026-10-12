$ErrorActionPreference = 'Stop'
$taskExe = Join-Path $PSScriptRoot 'NagiFlowD1.exe'
$taskWorkspace = Join-Path $PSScriptRoot 'Workspace'
$taskLog = Join-Path $PSScriptRoot 'studio-launch.log'
try {
    & $taskExe demo --workspace $taskWorkspace *> $taskLog
    if ($LASTEXITCODE -ne 0) { throw "NagiFlow could not start. See $taskLog" }
} catch {
    Add-Type -AssemblyName PresentationFramework
    [System.Windows.MessageBox]::Show($_.Exception.Message, 'NagiFlow') | Out-Null
}
