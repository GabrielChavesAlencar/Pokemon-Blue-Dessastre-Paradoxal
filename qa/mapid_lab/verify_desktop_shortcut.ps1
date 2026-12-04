param([string]$Installer, [string]$Revision, [string]$Csc)
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:GITHUB_REPOSITORY -ne 'GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal' -or
    $env:GITHUB_REF -ne 'refs/heads/qa/mapid-desktop-shortcut') { throw 'This fixture is runner-only.' }
$local = [Environment]::GetFolderPath('LocalApplicationData')
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$root = Join-Path $local 'BlueMapIDLabDeployment'
$cache = Join-Path $local 'BlueMapIDLabSetupCache'
$link = Join-Path $desktop 'Pokemon Blue - MapID Lab.lnk'
$oldRev = '1111111111111111111111111111111111111111'
$oldGame = Join-Path $root "versions/$oldRev/runtime/Game.exe"
$version = Join-Path $root "versions/$Revision"
$runtime = Join-Path $version 'runtime'
$game = Join-Path $runtime 'Game.exe'
$witness = Join-Path $runtime 'direct-launch.txt'
$oldWitness = Join-Path (Split-Path $oldGame) 'direct-launch.txt'
$owner = 'Blue MapID Lab - atalho direto para o jogo'
if ((Test-Path -LiteralPath $root) -or (Test-Path -LiteralPath $cache) -or
    (Test-Path -LiteralPath $link)) { throw 'Disposable runner was not clean.' }

function Hash([string]$p) {
    return (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()
}
function Invoke-Installer {
    $p = Start-Process -FilePath $Installer -ArgumentList '--install' -PassThru -Wait
    if ($p.ExitCode -ne 0) { throw "Fixture install check refused with $($p.ExitCode)." }
    if (Test-Path -LiteralPath $cache) { throw 'Same-revision fixture attempted to create a download cache.' }
}
function Inspect-Link {
    $obj = $shell.CreateShortcut($link)
    try {
        if ($obj.TargetPath -ne $game -or $obj.WorkingDirectory -ne $runtime -or
            $obj.Arguments -ne '' -or $obj.Description -ne $owner) { throw 'Wrong desktop target or working directory.' }
    } finally { [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($obj) }
}

[void](New-Item -ItemType Directory -Path $desktop -Force)
[void](New-Item -ItemType Directory -Path (Join-Path $runtime 'Data'),(Split-Path $oldGame) -Force)
$fixture = Join-Path $env:RUNNER_TEMP 'MapIDShortcutWitness.cs'
@'
using System;
using System.IO;
internal static class Witness {
  [STAThread] private static int Main(string[] args) {
    string here = AppDomain.CurrentDomain.BaseDirectory;
    string cwd = Environment.CurrentDirectory;
    if (args.Length != 0 || !String.Equals(cwd.TrimEnd('\\'), here.TrimEnd('\\'), StringComparison.OrdinalIgnoreCase)) return 7;
    File.WriteAllText(Path.Combine(here, "direct-launch.txt"), cwd);
    return 0;
  }
}
'@ | Set-Content -LiteralPath $fixture -Encoding utf8
& $Csc /nologo /target:winexe /platform:x64 "/out:$game" $fixture
if ($LASTEXITCODE -ne 0) { throw 'Cannot compile disposable game witness.' }
Copy-Item -LiteralPath $game -Destination $oldGame
$files = [ordered]@{}
foreach ($key in @('Game.exe','Game.ini','Data/Scripts.rxdata','Data/MapInfos.rxdata','Data/Tilesets.rxdata','mkxp.json')) {
    $p = Join-Path $runtime $key
    if ($key -ne 'Game.exe') { [IO.File]::WriteAllText($p,"fixture $key") }
    $files[$key] = @{ sha256 = Hash $p }
}
$manifest = Join-Path $version 'manifest.json'
[IO.File]::WriteAllText($manifest,(@{revision=$Revision;files=$files}| ConvertTo-Json -Depth 5 -Compress))
[IO.File]::WriteAllText((Join-Path $root '.mapid-deployment'),'blue-mapid-lab-deployment-v1')
$state = Join-Path $root 'state.json'
[IO.File]::WriteAllText($state,(@{schema='blue-mapid-lab-deployment-v1';current=@{revision=$Revision;manifest_sha256=(Hash $manifest)};previous=$null}|ConvertTo-Json -Depth 5 -Compress))
$before = Hash $state
$shell = New-Object -ComObject WScript.Shell
try {
    Invoke-Installer
    Inspect-Link
    $original = Hash $link
    $stamp = (Get-Item -LiteralPath $link).LastWriteTimeUtc
    Invoke-Installer
    Inspect-Link
    if ((Hash $link) -ne $original -or (Get-Item -LiteralPath $link).LastWriteTimeUtc -ne $stamp) { throw 'Repeated run rewrote an unchanged shortcut.' }
    $entry = $shell.CreateShortcut($link)
    $entry.TargetPath = $oldGame
    $entry.WorkingDirectory = Split-Path $oldGame
    $entry.Save()
    [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($entry)
    Invoke-Installer
    Inspect-Link
    Start-Process -FilePath $link
    for ($n = 0; $n -lt 40 -and !(Test-Path -LiteralPath $witness); $n++) { Start-Sleep -Milliseconds 250 }
    if (!(Test-Path -LiteralPath $witness) -or (Test-Path -LiteralPath $oldWitness) -or
        [IO.File]::ReadAllText($witness) -ne $runtime) { throw 'Windows shell did not launch the current Game.exe directly.' }
    $entry = $shell.CreateShortcut($link)
    $entry.Description = 'Par separado, não pertence ao instalador.'
    $entry.Save()
    [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($entry)
    $foreign = Hash $link
    Invoke-Installer
    if ((Hash $link) -ne $foreign -or (Hash $state) -ne $before) { throw 'Foreign shortcut or installed pointer changed.' }
    Write-Output 'MAPID_DESKTOP_SHORTCUT_OK direct_game=1 no_install_on_launch=1 current_no_rewrite=1 old_refreshed=1 foreign_preserved=1 recipe_unchanged=1'
} finally {
    [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($shell)
    if (Test-Path -LiteralPath $link) { Remove-Item -LiteralPath $link }
}
