param(
    [string]$Screen = "hub",
    [string]$Out = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
if ($Out -eq "") { $Out = "screenshots/$Screen.png" }
New-Item -ItemType Directory -Force -Path (Split-Path -Parent (Join-Path $root $Out)) | Out-Null
$full = Join-Path $root $Out
$target = $full.Replace("\", "/")
if (Test-Path $full) { Remove-Item $full -Force }

$godot = (Get-Command godot).Source
$arguments = @("--path", $root, "--resolution", "1280x720", "--", "--shot=$target", "--screen=$Screen")
$process = Start-Process -FilePath $godot -ArgumentList $arguments -NoNewWindow -Wait -PassThru
if ($process.ExitCode -ne 0) { throw "Godot exited $($process.ExitCode)" }
if (-not (Test-Path $full)) { throw "Screenshot was not written: $Out" }
Write-Host "Screenshot: $target"
