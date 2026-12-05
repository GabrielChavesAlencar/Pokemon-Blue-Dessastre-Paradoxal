"""Allowlisted read-only WER snapshot for one owned hosted startup fault per probe."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess
import time

STATUS_INTEGER_DIVIDE_BY_ZERO = 0xC0000094
_REPORTED = False
REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
ALLOWED = {"refs/heads/qa/mapid-physical-installer-parity",
           "refs/heads/qa/mapid-regional-opening-audio"}
NAMES = ("Game.exe", "SDL2.dll", "OpenAL32.dll", "opengl32.dll", "libgallium_wgl.dll", "libglapi.dll")

# Select the individual Event Data fields, not the locale-dependent message or
# XML for unrelated processes. Never write WER settings or collect memory dumps.
EVENT_QUERY = r'''
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$exe = [IO.Path]::GetFullPath($env:BLUE_MAPID_QA_FAULT_EXE)
$owned = [int]$env:BLUE_MAPID_QA_FAULT_PID
$candidates = Get-WinEvent -FilterHashtable @{
    LogName = 'Application'; ProviderName = 'Application Error'; Id = 1000
    StartTime = (Get-Date).AddMinutes(-2)
} -MaxEvents 50 -ErrorAction SilentlyContinue
foreach ($record in $candidates) {
    [xml]$xml = $record.ToXml()
    $data = @{}
    foreach ($child in $xml.Event.EventData.Data) { $data[$child.GetAttribute('Name')] = [string]$child.InnerText }
    if (!$data['AppPath'] -or !$data['ProcessId']) { continue }
    try {
        $app = [IO.Path]::GetFullPath($data['AppPath'])
        $proc = if ($data['ProcessId'] -match '^0x') {
            [Convert]::ToInt32($data['ProcessId'].Substring(2),16)
        } else { [int]$data['ProcessId'] }
    } catch { continue }
    if ($proc -ne $owned -or $app -ine $exe) { continue }
    if ($data['ExceptionCode'] -notmatch '^(0x)?c0000094$') { continue }
    [ordered]@{
        event_id = 1000; pid = $owned; code = '0xc0000094';
        module = [IO.Path]::GetFileName($data['ModuleName']);
        fault_offset = $data['FaultingOffset'];
    } | ConvertTo-Json -Compress
    return
}
'''


def is_native_startup_fault(status):
    return isinstance(status, int) and status & 0xffffffff == STATUS_INTEGER_DIVIDE_BY_ZERO


def report_startup_fault(job, pid, game, proof):
    """Report one exact owned-pid startup crash; never reinterpret a failed test."""
    global _REPORTED
    if (_REPORTED or os.name != "nt" or os.getenv("RUNNER_OS") != "Windows" or
            os.getenv("GITHUB_ACTIONS") != "true" or os.getenv("RUNNER_ENVIRONMENT") != "github-hosted" or
            os.getenv("GITHUB_REPOSITORY") != REPO or os.getenv("GITHUB_REF") not in ALLOWED or
            os.getenv("BLUE_MAPID_PHYSICAL_NATIVE_AUTHORIZED") != "1" or
            os.getenv("BLUE_MAPID_QA_NATIVE_CRASH_DIAGNOSTIC") != "1"):
        return
    status = job.poll(0)
    if (not is_native_startup_fault(status) or not isinstance(pid, int) or pid <= 0 or
            any((proof / name).exists() for name in ("title.txt", "title.txt.tmp", "error.txt"))):
        return
    temp = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    appdata = Path(os.environ["LOCALAPPDATA"]).resolve(strict=True)
    if not proof.resolve(strict=True).is_relative_to(temp) or not game.resolve(strict=True).is_relative_to(
            appdata / "BlueMapIDLabDeployment" / "versions"):
        return
    _REPORTED = True
    exe = game / "Game.exe"
    print(f"MAPID_HOSTED_NATIVE_STARTUP_EXCEPTION exit=0x{status & 0xffffffff:08x} title=0",
          flush=True)
    for name in NAMES:
        file = game / name
        if file.is_file() and not file.is_symlink():
            with file.open("rb") as stream:
                checksum = file_digest(stream, "sha256").hexdigest()
            print(f"MAPID_HOSTED_NATIVE_STARTUP_BINARY name={name} sha256={checksum}", flush=True)
    env = {k: v for k, v in os.environ.items()
           if not any(x in k.upper() for x in ("TOKEN", "SECRET", "PASSWORD"))}
    env.update(BLUE_MAPID_QA_FAULT_EXE=str(exe.resolve(strict=True)), BLUE_MAPID_QA_FAULT_PID=str(pid))
    for attempt in range(2):
        try:
            completed = subprocess.run(
                ["pwsh", "-NoProfile", "-NonInteractive", "-Command", EVENT_QUERY],
                env=env, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8",
                errors="strict", timeout=8, check=True,
            )
        except (subprocess.SubprocessError, OSError, UnicodeError):
            break
        if completed.stdout.strip():
            try:
                row = json.loads(completed.stdout)
                if row["event_id"] == 1000 and row["pid"] == pid and row["code"] == "0xc0000094":
                    safe = {key: row[key] for key in ("module", "code", "fault_offset")}
                    print("MAPID_HOSTED_NATIVE_STARTUP_WER " + json.dumps(safe, ensure_ascii=True), flush=True)
                    return
            except (KeyError, TypeError, ValueError):
                break
        if attempt == 0:
            time.sleep(1)
    print("MAPID_HOSTED_NATIVE_STARTUP_WER_UNAVAILABLE", flush=True)
