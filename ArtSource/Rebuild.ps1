param(
    [Parameter(Mandatory = $true)]
    [string]$EngineRoot,
    [ValidateSet('Model', 'Art', 'All')]
    [string]$Part = 'All'
)

# Keep imports isolated from the game until reviewed.
$ErrorActionPreference = 'Stop'
$editor = (Resolve-Path -LiteralPath (Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe')).Path
function Invoke-RushArtImport {
    param([string]$Project, [string]$Script)
    $projectFile = Join-Path $PSScriptRoot "$Project/$Project.uproject"
    $sourceFile = Join-Path $PSScriptRoot "$Project/$Script"
    $arguments = @($projectFile, '-run=pythonscript', "-script=$sourceFile", '-nullrhi',
        '-unattended', '-nosplash', '-nosound', '-NoShaderCompile', '-NoP4',
        '-NoLiveCoding', '-stdout', '-FullStdOutLogOutput', '-NoAnalytics')
    if ($Project -eq 'UECheck') { $arguments += '-NoAsyncLoadingThread' }
    & $editor @arguments
    if ($LASTEXITCODE -ne 0) { throw "UE failed while running $Script ($LASTEXITCODE)" }
}
if ($Part -ne 'Art') {
    Invoke-RushArtImport 'UECheck' 'import_m4.py'
    foreach ($name in 'Body', 'FL', 'FR', 'RL', 'RR') {
        if (!(Test-Path -LiteralPath (Join-Path $PSScriptRoot "UECheck/Content/M4/$name.uasset"))) {
            throw "Missing mesh $name"
        }
    }
}
if ($Part -ne 'Model') {
    foreach ($scriptName in 'create.py', 'build04.py', 'build05.py') {
        Invoke-RushArtImport 'Art' $scriptName
    }
    $assetPath = Join-Path $PSScriptRoot 'Art/Content/RushArt'
    $total = @(Get-ChildItem -LiteralPath $assetPath -Filter '*.uasset' -File).Count
    if ($total -lt 44) { throw "Expected 44 or more RushArt assets, found $total" }
}
Write-Output 'Import complete. The game Content folder has not been changed.'
