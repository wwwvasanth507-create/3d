. (Join-Path $PSScriptRoot 'env_paths.ps1')

$jdk = Get-JdkHome
$sdk = Get-AndroidSdkRoot
if (-not $jdk) { Write-Error 'OpenJDK 17 not found in C:\Users\wwwva\Tools\jdk17'; exit 1 }
if (-not $sdk) { Write-Error 'Android SDK not found in C:\Users\wwwva\Tools\android-sdk'; exit 1 }

$sdkmgr = Join-Path $sdk 'cmdline-tools\latest\bin\sdkmanager.bat'
if (-not (Test-Path $sdkmgr)) {
    Write-Error "sdkmanager.bat missing at $sdkmgr"
    exit 1
}

$env:JAVA_HOME = $jdk
$env:ANDROID_HOME = $sdk
$env:ANDROID_SDK_ROOT = $sdk
$env:PATH = "$jdk\bin;$sdk\cmdline-tools\latest\bin;$sdk\platform-tools;$env:PATH"

Write-Output "[ANDROID_SETUP] JAVA_HOME = $jdk"
Write-Output "[ANDROID_SETUP] ANDROID_HOME = $sdk"

# Accept Android SDK licenses automatically
Write-Output '[ANDROID_SETUP] Accepting SDK licenses...'
$yesInput = ('y' + "`n") * 25
$yesInput | & $sdkmgr --sdk_root=$sdk --licenses | Out-Null

# Install platform-tools, build-tools;36.1.0, platforms;android-36 (Godot 4.8 default)
$androidExe = Join-Path $sdk 'cmdline-tools\latest\bin\android.exe'
Write-Output '[ANDROID_SETUP] Installing platform-tools, build-tools;36.1.0, platforms;android-36...'
if (Test-Path $androidExe) {
    & $androidExe sdk install "platform-tools" "build-tools;36.1.0" "platforms;android-36"
} else {
    $yesInput | & $sdkmgr --sdk_root=$sdk "platform-tools" "build-tools;36.1.0" "platforms;android-36"
}
if ($LASTEXITCODE -ne 0) {
    Write-Error "sdkmanager package installation failed (exit $LASTEXITCODE)"
    exit $LASTEXITCODE
}

# Generate debug keystore for local APK testing if not already present
$ksDir = Join-Path $env:USERPROFILE '.android'
New-Item -ItemType Directory -Force -Path $ksDir | Out-Null
$debugKs = Join-Path $ksDir 'debug.keystore'
if (-not (Test-Path $debugKs)) {
    Write-Output '[ANDROID_SETUP] Creating local debug keystore...'
    & (Join-Path $jdk 'bin\keytool.exe') -genkey -v -keystore $debugKs -storepass android -alias androiddebugkey -keypass android -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Android Debug,O=Android,C=US"
}

# Configure Godot 4.8 editor settings so CLI exports find JDK & Android SDK automatically
$godotCfgDir = Join-Path $env:APPDATA 'Godot'
New-Item -ItemType Directory -Force -Path $godotCfgDir | Out-Null
$jdkSlash = $jdk -replace '\\', '/'
$sdkSlash = $sdk -replace '\\', '/'
$ksSlash = $debugKs -replace '\\', '/'

foreach ($fn in @('editor_settings-4.8.tres', 'editor_settings-4.tres')) {
    $cfgPath = Join-Path $godotCfgDir $fn
    $content = @"
[gd_resource type="EditorSettings" format=3]

[resource]
export/android/java_sdk_path = "$jdkSlash"
export/android/android_sdk_path = "$sdkSlash"
export/android/debug_keystore = "$ksSlash"
export/android/debug_keystore_user = "androiddebugkey"
export/android/debug_keystore_pass = "android"
"@
    if (-not (Test-Path $cfgPath)) {
        Set-Content -Path $cfgPath -Value $content -Encoding UTF8
        Write-Output "[ANDROID_SETUP] Wrote $cfgPath"
    } else {
        Write-Output "[ANDROID_SETUP] Existing settings preserved at $cfgPath (verify Android paths if needed)"
    }
}

Write-Output '[ANDROID_SETUP] COMPLETE.'
