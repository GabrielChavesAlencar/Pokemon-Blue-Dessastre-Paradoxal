$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
if (!$IsWindows -or $env:GITHUB_ACTIONS -cne 'true' -or $env:RUNNER_ENVIRONMENT -cne 'github-hosted' -or
    $env:GITHUB_REPOSITORY -cne 'GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal' -or
    $env:GITHUB_REF -cne 'refs/heads/qa/kalos-r12-manifest-aa' -or !$env:RUNNER_TEMP) {
    throw 'A/A requires its dedicated hosted Windows job.'
}
$env:MAPID_AA_KNOWN_LOCAL = [Environment]::GetFolderPath('LocalApplicationData')
if (!$env:MAPID_AA_KNOWN_LOCAL -or !$env:LOCALAPPDATA) { throw 'Missing runner local profile.' }
foreach ($base in @($env:LOCALAPPDATA, $env:MAPID_AA_KNOWN_LOCAL)) {
    foreach ($name in @('BlueMapIDLabDeployment','BlueMapIDLabSetupCache','PokemonBlueDessastreParadoxal')) {
        if (Get-Item -LiteralPath (Join-Path $base $name) -Force -ErrorAction SilentlyContinue) {
            throw "Existing installation or install cache refused: $name"
        }
    }
}

$revision = '373fccf77f6ee08d6aec00f288531dec65a9e0f5'
$root = Join-Path $env:RUNNER_TEMP 'kalos-r12-aa'
$cache = Join-Path $root 'BlueMapIDLabSetupCache'
$area = Join-Path $cache 'recipe-aa'
$project = Join-Path $area 'project'
$downloads = Join-Path $root 'tools'
$toolHashes = @{}
New-Item -ItemType Directory -Path $root | Out-Null
foreach ($folder in @($cache, $area, $project, $downloads, "$cache/source-archives", "$area/home")) {
    New-Item -ItemType Directory -Path $folder | Out-Null
}
[IO.File]::WriteAllText((Join-Path $cache '.blue-mapid-setup-owner'), 'blue-mapid-lab-setup-cache-v1', [Text.Encoding]::ASCII)

function Get-VerifiedFile($Key, $Url, $Expected, $Name) {
    $target = Join-Path $downloads $Name
    Invoke-WebRequest -Uri $Url -OutFile $target -TimeoutSec 300
    $actual = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -cne $Expected) { throw "Tool hash differs: $Key" }
    $toolHashes[$Key] = $actual
    return $target
}

function Invoke-Checked($Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Native QA command failed ($LASTEXITCODE): $([IO.Path]::GetFileName($Program))" }
}

$gitZip = Get-VerifiedFile 'git_sha256' 'https://github.com/git-for-windows/git/releases/download/v2.56.0.windows.4/MinGit-2.56.0.4-64-bit.zip' 'e3bf78351fe777fba47ddee5950082f8a98bb0f02604fdc7ba3ee2cb68ffa877' 'git.zip'
$pythonZip = Get-VerifiedFile 'python_sha256' 'https://www.python.org/ftp/python/3.14.10/python-3.14.10-embed-amd64.zip' '90905e64a840557d8c1bc4f5b74db3d7ee85e3ffb217611cac1c7813acea4159' 'python.zip'
$sevenPack = Get-VerifiedFile 'seven_zip_sha256' 'https://github.com/ip7z/7zip/releases/download/26.06/7z2606-extra.7z' '396c180f12d2247c24b0b1fcd482c6fc2a2700f61211ffede1061dd971f5e104' 'seven.7z'
$sevenBoot = Get-VerifiedFile 'seven_zip_bootstrap_sha256' 'https://github.com/ip7z/7zip/releases/download/26.06/7zr.exe' 'e80db2dad715a6c5adabe292d31ed54e11f4e9b99ca349827b50573b175891bc' '7zr.exe'
$mesaPack = Get-VerifiedFile 'mesa_sha256' 'https://github.com/pal1000/mesa-dist-win/releases/download/26.2.6/mesa3d-26.2.6-release-mingw.7z' 'da0f71d9181b672c1918f3c342f11118c687f6059a46b16502845160733cc388' 'mesa.7z'
Expand-Archive -LiteralPath $gitZip -DestinationPath "$area/git"
Expand-Archive -LiteralPath $pythonZip -DestinationPath "$area/python"
# Match the portable setup so subprocesses can import the checked-out recipe.
Get-ChildItem -LiteralPath "$area/python" -Filter '*._pth' -File |
    ForEach-Object { Remove-Item -LiteralPath $_.FullName }
Invoke-Checked $sevenBoot @('x', '-y', '-bd', $sevenPack, 'x64/7za.exe', "-o$area")
$seven = Join-Path $area 'x64/7za.exe'
Invoke-Checked $seven @('x', '-y', '-bd', $mesaPack, 'x64/opengl32.dll', 'x64/libglapi.dll', 'x64/libgallium_wgl.dll', "-o$root/mesa")
$toolHashes | ConvertTo-Json -Compress | Set-Content -LiteralPath "$root/tool-pins.json" -Encoding utf8

Get-ChildItem Env: | Where-Object Name -Match '^(GIT_|PYTHON|GCM_|SSH_AUTH_SOCK$|GH_TOKEN$|GITHUB_TOKEN$)' |
    ForEach-Object { Remove-Item -LiteralPath "Env:$($_.Name)" }
$env:GIT_CONFIG_NOSYSTEM = '1'
$env:GIT_CONFIG_GLOBAL = Join-Path $area 'home/empty.gitconfig'
New-Item -ItemType File -Path $env:GIT_CONFIG_GLOBAL | Out-Null
$env:GIT_TERMINAL_PROMPT = '0'
$env:GCM_INTERACTIVE = 'never'
$env:GIT_ALLOW_PROTOCOL = 'https'
$env:XDG_CONFIG_HOME = Join-Path $area 'home'
$env:GIT_CONFIG_COUNT = '2'
$env:GIT_CONFIG_KEY_0 = 'core.longpaths'
$env:GIT_CONFIG_VALUE_0 = 'true'
$env:GIT_CONFIG_KEY_1 = 'http.version'
$env:GIT_CONFIG_VALUE_1 = 'HTTP/1.1'
$env:PYTHONHOME = Join-Path $area 'python'
$env:PYTHONNOUSERSITE = '1'
$env:PYTHONUTF8 = '1'
$env:PYTHONUNBUFFERED = '1'
$env:LC_ALL = 'C'
$env:Path = "$area\git\cmd;$([Environment]::SystemDirectory);$env:WINDIR"
$git = Join-Path $area 'git/cmd/git.exe'
Invoke-Checked $git @('-C', $project, 'init', '-q')
Invoke-Checked $git @('-C', $project, 'remote', 'add', 'origin', 'https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal.git')
Invoke-Checked $git @('-C', $project, 'config', 'remote.origin.promisor', 'true')
Invoke-Checked $git @('-C', $project, 'config', 'remote.origin.partialclonefilter', 'blob:none')
Invoke-Checked $git @('-C', $project, 'config', 'core.longpaths', 'true')
Invoke-Checked $git @('-C', $project, 'config', 'core.autocrlf', 'false')
Invoke-Checked $git @('-C', $project, 'config', 'core.sparseCheckout', 'true')
@('/scripts/', '/qa/', '/data/', '/server/', '/docs/', '/assets/music/', '/site/assets/fan-pokemon.tar.gz',
  '/site/assets/fan-extras.tar.gz', '/site/public/data/', '/site/public/assets/future-eevee/sprites-atlas.png') |
    Set-Content -LiteralPath "$project/.git/info/sparse-checkout" -Encoding ascii
Invoke-Checked $git @('-C', $project, '-c', 'http.version=HTTP/1.1', 'fetch', '--no-tags', '--depth=1', '--filter=blob:none', 'origin', $revision)
Invoke-Checked $git @('-C', $project, '-c', 'http.version=HTTP/1.1', 'checkout', '--quiet', '--detach', $revision)

$python = Join-Path $area 'python/python.exe'
$launch = 'import os,runpy,sys; p=os.environ["MAPID_AA_SCRIPT"]; sys.path.insert(0, os.path.dirname(p)); runpy.run_path(p,run_name="__main__")'
Push-Location -LiteralPath $project
try {
    # Make the actual isolated comparison entry point resolve dependencies before expensive builds.
    $env:MAPID_AA_SCRIPT = Join-Path $PSScriptRoot 'compare_991_aa.py'
    Invoke-Checked $python @('-I', '-B', '-c', $launch, '--help')
    $env:MAPID_AA_SCRIPT = Join-Path $PSScriptRoot 'run_991_aa_arm.py'
    Invoke-Checked $python @('-I', '-B', '-c', $launch, 'A1')
    Invoke-Checked $python @('-I', '-B', '-c', $launch, 'A2')
    $env:MAPID_AA_SCRIPT = Join-Path $PSScriptRoot 'compare_991_aa.py'
    Invoke-Checked $python @('-I', '-B', '-c', $launch, 'compare')
}
finally {
    Pop-Location
}
