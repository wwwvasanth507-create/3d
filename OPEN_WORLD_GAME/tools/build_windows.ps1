. (Join-Path $PSScriptRoot 'env_paths.ps1')

$godot = Get-GodotExe
if (-not $godot) { Write-Error 'Godot not found'; exit 1 }

$outDir = Join-Path $script:ProjectRoot 'builds\windows'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$outExe = Join-Path $outDir 'MeridianCoast.exe'

Write-Output "[BUILD_WIN] Importing project assets..."
& $godot --headless --path $script:GodotProject --import

Write-Output "[BUILD_WIN] Exporting Windows executable to $outExe..."
& $godot --headless --path $script:GodotProject --export-release 'Windows Desktop' $outExe
if ($LASTEXITCODE -ne 0) {
    Write-Error "Windows export failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}
if (-not (Test-Path $outExe)) {
    Write-Error "Expected output exe missing: $outExe"
    exit 1
}
$sizeMB = [math]::Round((Get-Item $outExe).Length / 1MB, 2)
Write-Output "[BUILD_WIN] SUCCESS: $outExe ($sizeMB MB)"
