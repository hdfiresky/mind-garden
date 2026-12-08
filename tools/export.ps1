param(
    [switch]$Android,
    [switch]$Windows
)

# Release builds, following the same recipe as the other Godot projects here:
# the presets carry no signing key, so the APK is exported unsigned and then
# signed with apksigner using the release key kept outside the repository at
#     %APPDATA%\Godot\keystores\mind-garden-release.keystore
#     %APPDATA%\Godot\keystores\mind-garden-release.pass
# apksigner reads the password via "file:", so it never reaches the console,
# a commit or a log.
#
#   powershell -ExecutionPolicy Bypass -File tools/export.ps1            # both
#   powershell -ExecutionPolicy Bypass -File tools/export.ps1 -Android
#   powershell -ExecutionPolicy Bypass -File tools/export.ps1 -Windows

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not $Android -and -not $Windows) {
    $Android = $true
    $Windows = $true
}

$godot = (Get-Command godot).Source
$env:ANDROID_HOME = "C:\Users\hdhyd\AppData\Local\Android\Sdk"
$env:ANDROID_SDK_ROOT = $env:ANDROID_HOME
$env:JAVA_HOME = "C:\Program Files\Android\Android Studio\jbr"
$env:PATH = "$env:JAVA_HOME\bin;" + $env:PATH

if ($Android) {
    $version = (Select-String -Path "project.godot" -Pattern '^config/version="(.+)"').Matches[0].Groups[1].Value
    $apk = "build/android/MindGarden-$version-arm64-v8a.apk"
    New-Item -ItemType Directory (Split-Path $apk) -Force | Out-Null
    $code = 0
    & $godot --headless --path $root --export-release "Android ARM64" $apk 2>&1 | Out-Host
    if ($null -ne $LASTEXITCODE) { $code = $LASTEXITCODE }
    if (-not (Test-Path $apk)) { throw "Godot produced no APK" }
    if ($code -ne 0) { throw "Android export failed with exit $code" }

    $key = Join-Path $env:APPDATA "Godot\keystores\mind-garden-release.keystore"
    $passFile = Join-Path $env:APPDATA "Godot\keystores\mind-garden-release.pass"
    if (-not (Test-Path $key) -or -not (Test-Path $passFile)) {
        throw "missing release key or password file in $env:APPDATA\Godot\keystores"
    }
    $buildTools = Get-ChildItem (Join-Path $env:ANDROID_HOME "build-tools") -Directory |
        Sort-Object { [version]$_.Name } -Descending | Select-Object -First 1
    $apksigner = Join-Path $buildTools.FullName "apksigner.bat"

    $signed = "build/android/_signed.apk"
    & $apksigner sign --ks $key --ks-key-alias mindgarden --ks-pass "file:$passFile" --out $signed $apk
    if ($LASTEXITCODE -ne 0) { throw "apksigner failed with exit $LASTEXITCODE" }
    Move-Item -Force $signed $apk
    & $apksigner verify --print-certs $apk | Select-String -Pattern "Signer #1 certificate DN|SHA-256"
    Write-Host "APK: $apk ($([math]::Round((Get-Item $apk).Length / 1MB, 1)) MB, arm64-v8a, signed)"
}

if ($Windows) {
    $exe = "build/windows/MindGarden.exe"
    New-Item -ItemType Directory (Split-Path $exe) -Force | Out-Null
    $code = 0
    & $godot --headless --path $root --export-release "Windows Desktop" $exe 2>&1 | Out-Host
    if ($null -ne $LASTEXITCODE) { $code = $LASTEXITCODE }
    if (-not (Test-Path $exe)) { throw "Godot produced no executable" }
    if ($code -ne 0) { throw "Windows export failed with exit $code" }
    Write-Host "EXE: $exe ($([math]::Round((Get-Item $exe).Length / 1MB, 1)) MB)"
}
