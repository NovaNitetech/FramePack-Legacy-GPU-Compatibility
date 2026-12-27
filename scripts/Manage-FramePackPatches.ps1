param(
    [Parameter(Mandatory=$true)][string]$FramePackRoot,
    [ValidateSet('status','apply','restore')][string]$Action = 'status',
    [ValidateSet('all','attention','export')][string]$Patch = 'all'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $FramePackRoot).Path
$python = Join-Path $root 'venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "FramePack virtual environment Python not found: $python"
}
& $python (Join-Path $PSScriptRoot 'manage_patches.py') $Action --framepack-root $root --patch $Patch
exit $LASTEXITCODE
