# Runs the PC control tests against real windows on this desktop.
# It opens Notepad, Calculator and a small test window, and types into them.
# Close your own Notepad and Calculator windows first.
$ErrorActionPreference = 'Stop'
if (Get-Process notepad, win32calc, CalculatorApp -ErrorAction SilentlyContinue) {
    throw 'Close Notepad and Calculator first. These tests must not touch your windows.'
}
$dir = Join-Path $env:TEMP 'vayu-live'
New-Item -ItemType Directory -Force $dir | Out-Null
$csc = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
& $csc /nologo /target:winexe "/out:$dir\VayuFixture.exe" /r:System.Windows.Forms.dll /r:System.Drawing.dll "$PSScriptRoot\Fixture.cs"
if ($LASTEXITCODE) { throw 'The test window did not compile.' }
# The same window under a name that is not in the Start menu, so Vayu must leave it alone.
Copy-Item "$dir\VayuFixture.exe" "$dir\VayuEssay.exe" -Force

$menu = [Environment]::GetFolderPath('Programs')
$links = @{ 'Vayu Fixture' = "$dir\VayuFixture.exe"; 'Vayu Hidden Shell' = "$env:WINDIR\System32\cmd.exe" }
$shell = New-Object -ComObject WScript.Shell
try {
    foreach ($name in $links.Keys) {
        $link = $shell.CreateShortcut("$menu\$name.lnk")
        $link.TargetPath = $links[$name]
        $link.Save()
    }
    1..400 | ForEach-Object { "Line $_" } | Set-Content "$dir\long.txt"
    Start-Sleep -Seconds 3
    $env:VAYU_LIVE_DIR = $dir
    $ErrorActionPreference = 'Continue'
    cargo test --manifest-path "$PSScriptRoot\..\Cargo.toml" live_ -- --ignored --test-threads=1 --nocapture
    $code = $LASTEXITCODE
}
finally {
    foreach ($name in $links.Keys) { Remove-Item "$menu\$name.lnk" -ErrorAction SilentlyContinue }
    Get-Process VayuFixture, VayuEssay -ErrorAction SilentlyContinue | Stop-Process
}
exit $code
