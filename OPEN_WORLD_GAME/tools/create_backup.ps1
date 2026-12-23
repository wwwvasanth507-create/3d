. (Join-Path $PSScriptRoot 'env_paths.ps1')

$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$backupDir = Join-Path $script:ProjectRoot 'backups'
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null
$zipPath = Join-Path $backupDir "milestone_$stamp.zip"

$items = @(
    (Join-Path $script:ProjectRoot 'blender\scripts'),
    (Join-Path $script:ProjectRoot 'godot\project.godot'),
    (Join-Path $script:ProjectRoot 'godot\export_presets.cfg'),
    (Join-Path $script:ProjectRoot 'godot\scenes'),
    (Join-Path $script:ProjectRoot 'godot\scripts'),
    (Join-Path $script:ProjectRoot 'godot\shaders'),
    (Join-Path $script:ProjectRoot 'godot\ui'),
    (Join-Path $script:ProjectRoot 'godot\characters'),
    (Join-Path $script:ProjectRoot 'godot\vehicles'),
    (Join-Path $script:ProjectRoot 'godot\world'),
    (Join-Path $script:ProjectRoot 'godot\multiplayer'),
    (Join-Path $script:ProjectRoot 'tests'),
    (Join-Path $script:ProjectRoot 'tools'),
    (Join-Path $script:ProjectRoot 'documentation')
)
Compress-Archive -Path $items -DestinationPath $zipPath -Force
$sizeKB = [math]::Round((Get-Item $zipPath).Length / 1KB, 1)
Write-Output "[BACKUP] Created $zipPath ($sizeKB KB)"
