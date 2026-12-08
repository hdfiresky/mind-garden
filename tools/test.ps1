param()

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$godot = (Get-Command godot).Source

$tests = @("logic_test", "flow_test", "session_test", "audio_test", "assets_test")
foreach ($test in $tests) {
    Write-Host "=== $test ==="
    $args = @("--headless", "--path", $root, "-s", "tools/$test.gd")
    $process = Start-Process -FilePath $godot -ArgumentList $args -NoNewWindow -Wait -PassThru
    if ($process.ExitCode -ne 0) { throw "$test failed with exit $($process.ExitCode)" }
}
Write-Host "All Mind Garden tests passed."
