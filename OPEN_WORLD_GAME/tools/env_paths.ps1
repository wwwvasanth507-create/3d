# Centralized tool path resolution (portable user-space installs, zero admin required)
$ErrorActionPreference = 'Stop'

$script:ToolsRoot = 'C:\Users\wwwva\Tools'
$script:ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$script:GodotProject = Join-Path $script:ProjectRoot 'godot'

function Get-BlenderExe {
    $cmd = Get-Command blender -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $found = Get-ChildItem -Path (Join-Path $script:ToolsRoot 'blender') -Filter 'blender.exe' -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($found) { return $found.FullName }
    return $null
}

function Get-GodotExe {
    $cmd = Get-Command godot4, godot -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($cmd) { return $cmd.Source }
    $found = Get-ChildItem -Path (Join-Path $script:ToolsRoot 'godot') -Filter '*console.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $found) {
        $found = Get-ChildItem -Path (Join-Path $script:ToolsRoot 'godot') -Filter '*.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
    }
    if ($found) { return $found.FullName }
    return $null
}

function Get-JdkHome {
    if ($env:JAVA_HOME -and (Test-Path (Join-Path $env:JAVA_HOME 'bin\java.exe'))) { return $env:JAVA_HOME }
    $found = Get-ChildItem -Path (Join-Path $script:ToolsRoot 'jdk17') -Directory -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($found -and (Test-Path (Join-Path $found.FullName 'bin\java.exe'))) { return $found.FullName }
    return $null
}

function Get-AndroidSdkRoot {
    if ($env:ANDROID_HOME -and (Test-Path $env:ANDROID_HOME)) { return $env:ANDROID_HOME }
    $p = Join-Path $script:ToolsRoot 'android-sdk'
    if (Test-Path $p) { return $p }
    return $null
}

function Get-PythonExe {
    $candidates = @(
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"
    )
    foreach ($c in $candidates) {
        if (Test-Path $c) { return $c }
    }
    $blender = Get-BlenderExe
    if ($blender) {
        $bPy = Get-ChildItem -Path (Split-Path $blender -Parent) -Filter 'python.exe' -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($bPy) { return $bPy.FullName }
    }
    return $null
}
