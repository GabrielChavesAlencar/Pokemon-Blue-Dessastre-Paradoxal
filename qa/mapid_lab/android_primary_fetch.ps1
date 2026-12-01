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
$ownedProc = $null
$script:cliObservation = $null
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


function New-MegaProcess([string] $exe, [string[]] $argv) {
    $psi = [System.Diagnostics.ProcessStartInfo]::new()
    $psi.FileName = $exe
    $psi.WorkingDirectory = Split-Path -Parent $exe
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    foreach ($item in $argv) { $psi.ArgumentList.Add($item) }
    return [System.Diagnostics.Process]::Start($psi)
}

function Is-OwnedServer {
    if (-not $ownedProc -or $ownedProc.HasExited) { return $false }
    $rows = @(Existing-Server)
    return $rows.Count -eq 1 -and $rows[0].ProcessId -eq $ownedProc.Id -and
        [string]::Equals($rows[0].ExecutablePath,$ownedServer,[StringComparison]::OrdinalIgnoreCase)
}

function Cli-FailureCategory([string] $raw) {
    # Only the fixed classification leaves this function, never CLI text.
    if ($raw -match '(?im)http[^\r\n]{0,25}\b403\b|403\s+forbidden') { return 'vendor_http_403' }
    if ($raw -match '(?im)overquota|transfer quota|bandwidth quota') { return 'vendor_quota' }
    if ($raw -match '(?im)not logged in|not logged-in|login required|must log in') { return 'vendor_login_required' }
    if ($raw -match '(?im)invalid public link|link not found|public link[^\r\n]{0,40}(?:unavailable|expired|not found)') { return 'vendor_public_link_unavailable' }
    if ($raw -match '(?im)unable to execute|named pipe|not running|failed to access server|could not connect to server') { return 'local_server_ipc' }
    return 'unclassified_cli_failure'
}

function Invoke-MegaOnce([string] $client, [string[]] $argv, [int] $seconds, [string] $dest, [long] $limit) {
    $script:cliObservation = @{ category = 'not_started'; exit_code = $null; elapsed_ms = 0; bytes_observed = 0 }
    if (-not (Is-OwnedServer)) {
        $script:cliObservation.category = 'local_server_not_owned_or_gone'
        throw 'Exact portable MEGA server is not running'
    }
    $timer = [Diagnostics.Stopwatch]::StartNew()
    $p = $null
    try {
        $p = New-MegaProcess $client $argv
        $stdout = $p.StandardOutput.ReadToEndAsync()
        $stderr = $p.StandardError.ReadToEndAsync()
        while (-not $p.WaitForExit(200)) {
            if ($dest) { $script:cliObservation.bytes_observed = [long](Get-ChildItem -LiteralPath $dest -Force -File -Recurse |
                    Measure-Object Length -Sum).Sum }
            if ($dest -and $script:cliObservation.bytes_observed -gt $limit) {
                $script:cliObservation.category = 'size_limit'
                throw 'Anonymous transfer exceeds the size limit'
            }
            if ($timer.Elapsed.TotalSeconds -gt $seconds) {
                $script:cliObservation.category = 'timeout'
                throw 'Official CLI exceeded its time limit'
            }
        }
        $script:cliObservation.exit_code = $p.ExitCode
        if ($dest) { $script:cliObservation.bytes_observed = [long](Get-ChildItem -LiteralPath $dest -Force -File -Recurse |
                Measure-Object Length -Sum).Sum }
        $both = $stdout.Wait(1000) -and $stderr.Wait(1000)
        if (-not $both) {
            $script:cliObservation.category = 'local_cli_output_not_closed'
            throw 'Official CLI output pipes did not close'
        }
        if ($p.ExitCode -ne 0) {
            $script:cliObservation.category = Cli-FailureCategory ($stdout.Result + "`n" + $stderr.Result)
            throw 'Anonymous official CLI command failed'
        }
        if (-not (Is-OwnedServer)) {
            $script:cliObservation.category = 'local_server_not_owned_or_gone'
            throw 'Exact portable server changed during the command'
        }
        $script:cliObservation.category = 'ok'
        return $stdout.Result
    } catch {
        if ($script:cliObservation.category -ceq 'not_started') {
            $script:cliObservation.category = 'local_cli_start_or_io_failure'
        }
        throw
    } finally {
        $script:cliObservation.elapsed_ms = $timer.ElapsedMilliseconds
        if ($p) {
            if (-not $p.HasExited) { $p.Kill($true); [void]$p.WaitForExit(3000) }
            $p.Dispose()
        }
    }
}

function Download-PublicApk([string] $client, [string] $link, [string] $label, [long] $limit) {
    $dest = Join-Path $root "$label-download"
    New-Item -ItemType Directory -Path $dest | Out-Null
    [void](Invoke-MegaOnce $client @('get',$link,$dest) 95 $dest $limit)
    $got = @(Get-ChildItem -LiteralPath $dest -Force -File)
    if ($got.Count -ne 1 -or $got[0].Extension -cne '.apk' -or $got[0].Length -lt 1048576 -or
        $got[0].Length -gt $limit -or ($got[0].Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        $script:cliObservation.category = 'unexpected_destination_shape'
        throw 'Official payload was not the single bounded APK expected'
    }
    Move-Item -LiteralPath $got[0].FullName -Destination (Join-Path $root "$label.apk")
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
    foreach ($binary in @($client,$server)) {
        $f = Get-Item -LiteralPath $binary
        if (($f.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
            -not $f.FullName.StartsWith($bin + [IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)) {
            throw 'Official executable must be a non-linked file under the extraction root'
        }
    }
    $clientSig = Approved-MegaSigner $client
    $serverSig = Approved-MegaSigner $server
    if ($clientSig.publisher -cne $installerSig.publisher -or $serverSig.publisher -cne $installerSig.publisher -or
        $clientSig.certificate_sha256 -cne $serverSig.certificate_sha256) {
        throw 'Official package signer identities disagree'
    }
    $stage = 'start signed portable MEGAcmd server'
    $ownedServer = $server
    $script:lastHttpStatus = $null
    $script:cliObservation = @{category = 'local_server_start_failed'; exit_code = $null; elapsed_ms = 0; bytes_observed = 0}
    if (@(Existing-Server).Count -ne 0) { throw 'Refusing a preexisting MEGA server at launch' }
    # Production MEGAclient autostart looks in the Windows KnownFolder
    # LocalAppData\MEGAcmd, not cwd. Start the exact signed portable peer.
    $ownedProc = New-MegaProcess $ownedServer @()
    $null = $ownedProc.StandardOutput.ReadToEndAsync()
    $null = $ownedProc.StandardError.ReadToEndAsync()
    $wait = [Diagnostics.Stopwatch]::StartNew()
    do {
        if ($ownedProc.HasExited) {
            $script:cliObservation.exit_code = $ownedProc.ExitCode
            throw 'Signed portable process exited before readiness'
        }
        Start-Sleep -Milliseconds 250
        $serverReady = Is-OwnedServer
    } until (($serverReady -and $wait.ElapsedMilliseconds -ge 1500) -or $wait.Elapsed.TotalSeconds -gt 8)
    $script:cliObservation.elapsed_ms = $wait.ElapsedMilliseconds
    if (-not $serverReady) { throw 'Signed portable process did not become the sole owned server' }
    $stage = 'signed portable server version over IPC'
    # A local version IPC request is not an extra remote download attempt.
    $versionText = Invoke-MegaOnce $client @('version') 8 '' 0
    if ($versionText -notmatch '(?m)^MEGAcmd version: [0-9]+\.[0-9]+\.[0-9]+(?:\.[0-9]+)?') {
        $script:cliObservation.category = 'local_ipc_version_not_verified'
        throw 'Official local version response not observed'
    }
    $versionText = $null
    $stage = 'anonymous official JoiPlay transfer'
    Download-PublicApk $client $launcherLink 'joiplay' 50331648
    $stage = 'anonymous official RPG Maker transfer'
    Download-PublicApk $client $pluginLink 'rpgmaker' 125829120
    $stage = 'read-only APK fingerprint and manifest'
    $tools = @{ upstream = $installerSource; publisher_catalogue = $catalogue; publisher_catalogue_sha256 = $catalogueSha;
        publisher_release = $release; installer = $installerSig;
        client = $clientSig; server = $serverSig; installer_executed = $false;
        explicit_portable_server_ready = $true }
    $tools | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $root 'transport.json') -Encoding utf8NoBOM
    python -B qa/mapid_lab/android_apk_preflight.py
    if ($LASTEXITCODE -ne 0) { throw 'APK preflight refused' }
} catch {
    $data = @{ stage = $stage; result = 'blocked'; revision = $env:GITHUB_SHA;
               http_status_when_applicable = $script:lastHttpStatus; cli_observation = $script:cliObservation;
               apk_installed = $false;
               game_started = $false; external_accounts_used = $false }
    if (-not (Test-Path -LiteralPath $receipt)) {
        $data | ConvertTo-Json | Set-Content -LiteralPath $receipt -Encoding utf8NoBOM
    }
    throw "Acquisition blocked: $stage"
} finally {
    # Handle points only to the process we expressly launched; no named/global
    # process cleanup and no installed MEGAcmd fallback or registry edits.
    if ($ownedProc) {
        try {
            if (-not $ownedProc.HasExited) { $ownedProc.Kill($true); [void]$ownedProc.WaitForExit(3000) }
        } finally {
            $ownedProc.Dispose()
        }
    }
    Remove-Item -LiteralPath $root -Recurse -Force -ErrorAction SilentlyContinue
}
