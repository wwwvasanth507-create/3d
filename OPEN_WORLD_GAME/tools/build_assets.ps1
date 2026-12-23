. (Join-Path $PSScriptRoot 'env_paths.ps1')

$blender = Get-BlenderExe
if (-not $blender) {
    Write-Error 'Blender executable not found in PATH or C:\Users\wwwva\Tools\blender'
    exit 1
}

$masterScript = Join-Path $script:ProjectRoot 'blender\scripts\build_all_assets.py'
Write-Output "[BUILD_ASSETS] Using Blender: $blender"
Write-Output "[BUILD_ASSETS] Running: $masterScript"
& $blender --background --factory-startup --python-exit-code 1 --python $masterScript
if ($LASTEXITCODE -ne 0) {
    Write-Error "Blender asset generation failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}
Write-Output '[BUILD_ASSETS] Asset generation & export completed successfully.'
