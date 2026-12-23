. (Join-Path $PSScriptRoot 'env_paths.ps1')

$py = Get-PythonExe
$godot = Get-GodotExe
if (-not $py) { Write-Error 'Python not found'; exit 1 }
if (-not $godot) { Write-Error 'Godot not found'; exit 1 }

Write-Output '=== STEP 1: Validate Blender Assets & Manifest ==='
& $py (Join-Path $script:ProjectRoot 'tests\validate_assets.py')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Output '=== STEP 2: Godot Headless Import Scan ==='
& $godot --headless --path $script:GodotProject --import
if ($LASTEXITCODE -ne 0) {
    Write-Output "Warning: Godot import returned exit code $LASTEXITCODE"
}

Write-Output '=== STEP 3: Godot Headless Smoke Test ==='
& $godot --headless --path $script:GodotProject --script (Join-Path $script:ProjectRoot 'tests\godot_smoke_test.gd')
if ($LASTEXITCODE -ne 0) {
    Write-Error "Godot smoke test failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}
Write-Output '=== ALL AUTOMATED TESTS PASSED ==='
