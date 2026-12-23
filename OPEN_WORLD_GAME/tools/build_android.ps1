. (Join-Path $PSScriptRoot 'env_paths.ps1')

$godot = Get-GodotExe
$jdk = Get-JdkHome
$sdk = Get-AndroidSdkRoot

if (-not $godot) { Write-Error 'Godot not found'; exit 1 }
if (-not $jdk) { Write-Error 'JDK 17 not found'; exit 1 }
if (-not $sdk) { Write-Error 'Android SDK not found'; exit 1 }

$env:JAVA_HOME = $jdk
$env:ANDROID_HOME = $sdk
$env:ANDROID_SDK_ROOT = $sdk
$env:PATH = "$jdk\bin;$sdk\platform-tools;$sdk\cmdline-tools\latest\bin;$env:PATH"

$outDir = Join-Path $script:ProjectRoot 'builds\android'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$outApk = Join-Path $outDir 'MeridianCoast.apk'

Write-Output "[BUILD_ANDROID] Exporting debug APK to $outApk..."
& $godot --headless --path $script:GodotProject --export-debug 'Android' $outApk
if ($LASTEXITCODE -ne 0) {
    Write-Error "Android APK export failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}
if (-not (Test-Path $outApk)) {
    Write-Error "Expected output APK missing: $outApk"
    exit 1
}
$sizeMB = [math]::Round((Get-Item $outApk).Length / 1MB, 2)
Write-Output "[BUILD_ANDROID] SUCCESS: $outApk ($sizeMB MB)"
