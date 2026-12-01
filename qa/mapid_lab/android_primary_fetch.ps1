# Only for the isolated Windows runner. Never run the MEGAcmd installer or APKs.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
if ($env:GITHUB_ACTIONS -cne 'true' -or $env:RUNNER_OS -cne 'Windows' -or
    $env:GITHUB_REPOSITORY -cne 'GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal' -or
    $env:GITHUB_REF -cne 'refs/heads/feature/mapid-blocos-regionais') { throw 'Hosted lab only' }
$root = Join-Path $env:RUNNER_TEMP 'mapid-w08b-acquisition'
if (Test-Path -LiteralPath $root) { throw 'Temporary destination already exists' }
New-Item -ItemType Directory -Path $root | Out-Null
$receipt = Join-Path $env:RUNNER_TEMP 'mapid-w08b-acquisition.json'
if (Test-Path -LiteralPath $receipt) { throw 'Receipt already exists' }
$stage = 'initialize'
$installerSource = 'https://mega.nz/MEGAcmdSetup64.exe'
$catalogue = 'https://www.joiplay.net/assets/json/downloads.json'
$release = 'https://www.patreon.com/joiplay/posts/joiplay-1-21-000-150752797'
$launcherLink = 'https://mega.nz/file/br4nwQ4b#rAPGU8CikRV9_aSeO88lmIzfpKRPcSWBdZP-Dka_xCQ'
$pluginLink = 'https://mega.nz/file/W6YGSICD#6STWXjcEBdg31MNdvAstIz_4PjFAbKPR1R8DNGSbOlk'
$ownedServer = $null
$script:lastHttpStatus = $null

function Approved-MegaSigner([string] $file) {
    $s = Microsoft.PowerShell.Security\Get-AuthenticodeSignature -LiteralPath $file
    if ($s.Status -ne 'Valid' -or -not $s.SignerCertificate) { throw 'MEGA Authenticode failed' }
    $rdns = $s.SignerCertificate.SubjectName.Format($true) -split "`r?`n" | ForEach-Object { $_.Trim() }
    $legacy = $rdns -ccontains 'O=Mega Limited'
    $current = ($rdns -ccontains 'O=MEGA Privacy LLC') -and ($rdns -ccontains 'C=HU') -and
        (($rdns -ccontains 'SERIALNUMBER=13-09-239012') -or
         ($rdns -ccontains 'OID.2.5.4.5=13-09-239012') -or ($rdns -ccontains '2.5.4.5=13-09-239012'))
    if (-not ($legacy -xor $current)) { throw 'Unrecognized MEGA publisher identity' }
    $cert = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($s.SignerCertificate.RawData)).ToLowerInvariant()
    return @{ publisher = $(if ($legacy) { 'Mega Limited' } else { 'MEGA Privacy LLC (HU, 13-09-239012)' });
        certificate_sha256 = $cert; binary_sha256 = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() }
}

function Fetch-Bounded([string] $url, [string] $path, [long] $cap) {
    $args = @('--silent','--show-error','--fail','--proto','=https','--connect-timeout','12',
        '--max-time','90','--max-filesize',[string]$cap,'--output',$path,'--write-out','%{http_code}')
    $script:lastHttpStatus = $null
    $status = & curl.exe @args $url
    $commandCode = $LASTEXITCODE
    if ([string]$status -cmatch '^[0-9]{3}$') { $script:lastHttpStatus = [int]$status }
    if ($commandCode -ne 0 -or $script:lastHttpStatus -ne 200 -or -not (Test-Path -LiteralPath $path -PathType Leaf) -or
        (Get-Item -LiteralPath $path).Length -gt $cap) { throw 'Official HTTPS transport failed' }
}

function Existing-Server {
    return @(Get-CimInstance Win32_Process -Filter "Name='MEGAcmdServer.exe'")
}

function Download-PublicApk([string] $client, [string] $link, [string] $label, [long] $limit) {
    $dest = Join-Path $root "$label-download"
    New-Item -ItemType Directory -Path $dest | Out-Null
    $psi = [System.Diagnostics.ProcessStartInfo]::new()
    $psi.FileName = $client
    $psi.WorkingDirectory = Split-Path -Parent $client
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    foreach ($item in @('get',$link,$dest)) { $psi.ArgumentList.Add($item) }
    $p = [System.Diagnostics.Process]::Start($psi)
    try {
        # Drain external output without echoing public link keys, paths or
        # profile details. The disposable runner never opens MEGA accounts.
        $stdout = $p.StandardOutput.ReadToEndAsync()
        $stderr = $p.StandardError.ReadToEndAsync()
        $timer = [Diagnostics.Stopwatch]::StartNew()
        while (-not $p.WaitForExit(200)) {
            $size = (Get-ChildItem -LiteralPath $dest -Force -File -Recurse | Measure-Object Length -Sum).Sum
            if ($timer.Elapsed.TotalSeconds -gt 95 -or $size -gt $limit) { throw 'Public APK transfer outside cap' }
        }
        if ($p.ExitCode -ne 0) { throw 'Anonymous public APK transport failed' }
        $got = @(Get-ChildItem -LiteralPath $dest -Force -File)
        if ($got.Count -ne 1 -or $got[0].Extension -cne '.apk' -or $got[0].Length -lt 1048576 -or
            $got[0].Length -gt $limit -or ($got[0].Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'Official payload was not the single bounded APK expected'
        }
        Move-Item -LiteralPath $got[0].FullName -Destination (Join-Path $root "$label.apk")
    } finally {
        if (-not $p.HasExited) { $p.Kill($true); [void]$p.WaitForExit(3000) }
        $p.Dispose()
    }
}

try {
    $stage = 'independent official older release catalogue'
    $page = Join-Path $root 'publisher-catalogue.json'
    # This is the vendor's own public download catalog for the two approved
    # older releases, not a way to retry or vary access to another service.
    Fetch-Bounded $catalogue $page 32768
    $catalogueSha = (Get-FileHash -LiteralPath $page -Algorithm SHA256).Hash.ToLowerInvariant()
    $rows = Get-Content -LiteralPath $page -Raw | ConvertFrom-Json
    $launch = @($rows | Where-Object { $_.title -ceq 'JoiPlay' -and $_.version -ceq '1.21.000' -and
                                               $_.type -ceq 'APK' -and $_.date -ceq '2026-02-14' })
    $plugin = @($rows | Where-Object { $_.title -ceq 'RPG Maker Plugin' -and $_.version -ceq '1.22.00' -and
                                                $_.type -ceq 'APK' -and $_.date -ceq '2026-02-14' })
    if ($launch.Count -ne 1 -or $plugin.Count -ne 1 -or $launch[0].link -cne $launcherLink -or $plugin[0].link -cne $pluginLink) {
        throw 'Exact approved older public pair not present'
    }
    Remove-Item -LiteralPath $page
    $stage = 'official MEGAcmd package'
    $installer = Join-Path $root 'MEGAcmdSetup64.exe'
    Fetch-Bounded $installerSource $installer 67108864
    $installerSig = Approved-MegaSigner $installer
    $stage = 'verified MEGAcmd portable extraction'
    if (@(Existing-Server).Count -ne 0) { throw 'Refusing a preexisting MEGA server' }
    foreach ($profile in @((Join-Path $env:USERPROFILE '.megaCmd'), (Join-Path $env:LOCALAPPDATA 'MEGAcmd'))) {
        if (Test-Path -LiteralPath $profile) { throw 'Refusing a preexisting MEGA profile' }
    }
    $bin = Join-Path $root 'cli'
    $seven = Join-Path $env:ProgramFiles '7-Zip/7z.exe'
    if (-not (Test-Path -LiteralPath $seven -PathType Leaf)) { throw 'Runner extractor missing' }
    & $seven x $installer "-o$bin" -y | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Official package extraction failed' }
    $pairs = @(Get-ChildItem -LiteralPath $bin -Recurse -File -Filter 'MEGAclient.exe' |
        Where-Object { Test-Path -LiteralPath (Join-Path $_.DirectoryName 'MEGAcmdServer.exe') -PathType Leaf })
    if ($pairs.Count -ne 1) { throw 'Official command binary pair not found' }
    $client = $pairs[0].FullName
    $server = Join-Path $pairs[0].DirectoryName 'MEGAcmdServer.exe'
    $clientSig = Approved-MegaSigner $client
    $serverSig = Approved-MegaSigner $server
    if ($clientSig.publisher -cne $installerSig.publisher -or $serverSig.publisher -cne $installerSig.publisher) {
        throw 'Official package signer identities disagree'
    }
    $ownedServer = $server
    $script:lastHttpStatus = $null
    $stage = 'anonymous official JoiPlay transfer'
    Download-PublicApk $client $launcherLink 'joiplay' 50331648
    $stage = 'anonymous official RPG Maker transfer'
    Download-PublicApk $client $pluginLink 'rpgmaker' 125829120
    $stage = 'read-only APK fingerprint and manifest'
    $tools = @{ upstream = $installerSource; publisher_catalogue = $catalogue; publisher_catalogue_sha256 = $catalogueSha;
        publisher_release = $release; installer = $installerSig;
        client = $clientSig; server = $serverSig; installer_executed = $false }
    $tools | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $root 'transport.json') -Encoding utf8NoBOM
    python -B qa/mapid_lab/android_apk_preflight.py
    if ($LASTEXITCODE -ne 0) { throw 'APK preflight refused' }
} catch {
    $data = @{ stage = $stage; result = 'blocked'; revision = $env:GITHUB_SHA;
               http_status_when_applicable = $script:lastHttpStatus; apk_installed = $false;
               game_started = $false; external_accounts_used = $false }
    if (-not (Test-Path -LiteralPath $receipt)) {
        $data | ConvertTo-Json | Set-Content -LiteralPath $receipt -Encoding utf8NoBOM
    }
    throw "Acquisition blocked: $stage"
} finally {
    if ($ownedServer) {
        # Only the exact executable verified above, on this disposable job,
        # and only if there was no MEGA server before the test.
        foreach ($process in Existing-Server) {
            if ([string]::Equals($process.ExecutablePath,$ownedServer,[StringComparison]::OrdinalIgnoreCase)) {
                Stop-Process -Id $process.ProcessId -ErrorAction SilentlyContinue
            }
        }
    }
    Remove-Item -LiteralPath $root -Recurse -Force -ErrorAction SilentlyContinue
}
