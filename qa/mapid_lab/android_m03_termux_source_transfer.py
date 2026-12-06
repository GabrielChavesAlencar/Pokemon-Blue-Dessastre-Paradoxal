"""Send only the verified source-code bundle to the disposable Termux terminal."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
import re
from pathlib import Path
import secrets
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import time
import xml.etree.ElementTree as ET

from android_m03_normal_boot_contract import PREFIX
from android_m03_source_only_bundle import main as build_bundle

REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH = "refs/heads/qa/mapid-m03-source-bootstrap"
SERIAL = "emulator-5556"

def need(ok, message):
    if not ok:
        raise ValueError(message)

CONTROLLER = "com.google.android.permissioncontroller"
CONTROLLER_ID = "com.android.permissioncontroller:id/"
STORAGE_QUESTION = "Allow Termux to access photos, videos, music, audio, and other files on this device?"
UI_PATH = "/data/local/tmp/mapid-termux-storage-ui.xml"

def send_terminal_line(cmd, line):
    cmd("shell", "input text " + shlex.quote(line.replace(" ", "%s")), timeout=30)
    cmd("shell", "input", "keyevent", "66")

def guest_ui(cmd):
    cmd("shell", "uiautomator", "dump", UI_PATH, timeout=14)
    raw = cmd("shell", "cat", UI_PATH, timeout=8)
    need(raw.startswith("<?xml") and "<!DOCTYPE" not in raw and len(raw) < 280_000,
         "unexpected emulator UI XML")
    return list(ET.fromstring(raw).iter("node"))

def approved_storage_target(nodes):
    controller_nodes = [a for a in nodes if a.get("package") == CONTROLLER]
    messages = [a for a in controller_nodes if a.get("resource-id") == CONTROLLER_ID+"permission_message"
                and a.get("text") == STORAGE_QUESTION]
    buttons = [a for a in controller_nodes if a.get("resource-id") == CONTROLLER_ID+"permission_allow_button"
               and a.get("text") == "Allow" and a.get("enabled") == a.get("clickable") == "true"]
    if len(messages) != 1 or len(buttons) != 1:
        return None
    match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", buttons[0].get("bounds", ""))
    if match is None:
        return None
    x1, y1, x2, y2 = map(int, match.groups())
    if not (0 <= x1 < x2 <= 3000 and 0 <= y1 < y2 <= 3000):
        return None
    return str((x1+x2)//2), str((y1+y2)//2)

def is_termux_terminal(nodes):
    return any(a.get("package") == "com.termux" and
               (a.get("class") == "com.termux.view.TerminalView" or
                a.get("resource-id") == "com.termux:id/terminal_view") for a in nodes)

def grant_and_install(cmd):
    # The operator approved shared storage only on this single disposable Termux guest.
    # Do not act on Settings, a second prompt, a phone, or a nonmatching permission.
    need(cmd("shell", "getprop", "ro.kernel.qemu") == "1" and
         cmd("shell", "getprop", "ro.build.version.sdk") == "35" and
         cmd("shell", "pm", "list", "packages", "-3") == "package:com.termux" and
         is_termux_terminal(guest_ui(cmd)),
         "unexpected guest identity or Termux terminal")
    send_terminal_line(cmd, "termux-setup-storage")
    end = time.monotonic() + 30
    while time.monotonic() < end:
        nodes = guest_ui(cmd)
        point = approved_storage_target(nodes)
        if point is not None:
            windows = cmd("shell", "dumpsys", "window", "windows")
            activity = cmd("shell", "dumpsys", "activity", "activities")
            # Some hosted API 35 images omit mCurrentFocus from the windows-only
            # dump. Require the system dialog in Android's records plus an exact
            # fresh UIAutomator active-window snapshot, not one optional field.
            need(any("GrantPermissionsActivity" in line and CONTROLLER in line
                     for line in (windows + "\n" + activity).splitlines()),
                 "Android did not identify the system permission dialog")
            need(approved_storage_target(guest_ui(cmd)) == point, "permission screen changed")
            cmd("shell", "input", "tap", *point)
            print("M03_TERMUX_STORAGE_APPROVED_UI guest_only=true app=com.termux", flush=True)
            break
        time.sleep(2)
    else:
        raise ValueError("approved Termux storage permission prompt was not present")

    end = time.monotonic() + 30
    while time.monotonic() < end:
        top = cmd("shell", "dumpsys", "activity", "activities")
        if any("com.termux/" in line and ("topResumedActivity" in line or "mResumedActivity" in line)
               for line in top.splitlines()) and is_termux_terminal(guest_ui(cmd)):
            break
        time.sleep(2)
    else:
        raise ValueError("Termux terminal did not resume after storage approval")

    token = "M03INSTALL_" + secrets.token_hex(14)
    proof = ("import tempfile; "
             "f=tempfile.NamedTemporaryFile(prefix='m03-guest-probe-',dir='/storage/emulated/0/Download'); "
             "f.write(b'm03'); f.flush(); f.seek(0); assert f.read()==b'm03'; f.close()")
    send_terminal_line(
        cmd, "python -c " + shlex.quote(proof) +
        " && /system/bin/log -p i -t MapIDTermux " + token + "_STORAGE_OK"
        " && (python -u INSTALAR-MAPID-PREVIA.py > m03-install.log 2>&1; "
        "rc=$?; if [ \"$rc\" = 0 ]; then python -u INSTALAR-MAPID-PREVIA.py >> m03-install.log 2>&1; rc=$?; fi; "
        "/system/bin/log -p i -t MapIDTermux " + token + "_EXIT_$rc)",
    )
    end = time.monotonic() + 660
    storage_seen = False
    while time.monotonic() < end:
        logs = cmd("logcat", "-b", "main", "-d", "-s", "MapIDTermux:I", "*:S")
        if not storage_seen and token + "_STORAGE_OK" in logs:
            print("M03_TERMUX_SHARED_DOWNLOAD_READ_WRITE_OK guest_only=true probe_removed=true", flush=True)
            storage_seen = True
        result = re.search(re.escape(token) + r"_EXIT_(\d+)\b", logs)
        if result:
            # Read just selected private test output through Termux; no guest file
            # pulling, APK/game transfer, or personal data exposed to CI.
            code = int(result[1])
            send_terminal_line(cmd, "tail -n 12 m03-install.log | while IFS= read -r line; do "
                               "/system/bin/log -p i -t MapIDTermux \"" + token + "_TRACE $line\"; done; "
                               "/system/bin/log -p i -t MapIDTermux " + token + "_TRACE_DONE")
            trace = ""
            for _ in range(10):
                trace = cmd("logcat", "-b", "main", "-d", "-s", "MapIDTermux:I", "*:S")
                if token + "_TRACE_DONE" in trace:
                    break
                time.sleep(1)
            rows = [row.split(token + "_TRACE ", 1)[1][:400]
                    for row in trace.splitlines() if token + "_TRACE " in row]
            for row in rows:
                print("M03_TERMUX_INSTALL_TRACE " + row, flush=True)
            root_pattern = r"(" + re.escape(PREFIX) + r"[a-f0-9]{24})"
            installed = [m[1] for row in rows if (m := re.fullmatch(
                r"M03_TERMUX_PREVIEW_SOURCE_INSTALLED ruby_required=false release=false root=" + root_pattern, row))]
            repeated = [m[1] for row in rows if (m := re.fullmatch(
                r"M03_TERMUX_PREVIEW_NOOP git_invocations=0 writes=0 root=" + root_pattern, row))]
            need(storage_seen and code == 0 and len(installed) == 1 and installed == repeated,
                 f"Termux installer failed or lacks matching verified install/no-op receipts (exit {code})")
            print("M03_REAL_TERMUX_PREVIEW_SOURCE_INSTALL_OK guest_only=true source_only=true "
                  "shared_manifest_verified=true repeat_noop=true joiplay_not_tested=true release=false", flush=True)
            return
        if not storage_seen and time.monotonic() > end - 600:
            raise ValueError("Termux did not confirm the authorized Download read/write probe")
        time.sleep(5)
    raise ValueError("Termux source installer timed out after storage preflight")

def transfer(adb):
    def cmd(*args, timeout=20):
        return subprocess.check_output([str(adb), "-s", SERIAL, *args], timeout=timeout,
                                       stderr=subprocess.STDOUT).decode("utf-8", "replace").strip()
    need(cmd("shell", "getprop", "ro.kernel.qemu") == "1" and
         cmd("shell", "pm", "list", "packages", "-3") == "package:com.termux",
         "unexpected Android guest inventory")
    top = cmd("shell", "dumpsys", "activity", "activities")
    need(any(("topResumedActivity" in line or "mResumedActivity" in line) and
             "com.termux/" in line for line in top.splitlines()), "Termux terminal is not the foreground app")
    with TemporaryDirectory(prefix="m03-termux-code-", dir=Path(os.environ["RUNNER_TEMP"])) as tmp:
        archive = Path(tmp)/"MapID-Android-Preview-Source-QA.zip"
        build_bundle(archive)
        blob = archive.read_bytes()
        need(0 < len(blob) < 600_000, "source bundle exceeded code-only limit")
        checksum = hashlib.sha256(blob).hexdigest()
        token = secrets.token_hex(14)
        endpoint = "/" + token + "/source.zip"
        did_get = threading.Event()
        class Transfer(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass
            def do_GET(self):
                if self.path != endpoint:
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Length", str(len(blob)))
                self.end_headers()
                self.wfile.write(blob)
                did_get.set()
        with ThreadingHTTPServer(("127.0.0.1", 0), Transfer) as server:
            port = server.server_address[1]
            listener = f"tcp:{port}"
            before = cmd("reverse", "--list")
            need(listener not in before, "unexpected existing loopback transfer")
            cmd("reverse", listener, listener)
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                line = ("mkdir m03-source-check && cd m03-source-check && "
                        f"curl -fsS http://127.0.0.1:{port}{endpoint} -o source.zip && "
                        f"echo {checksum} source.zip | sha256sum -c - && "
                        "python -m zipfile -e source.zip . && "
                        "python INSTALAR-MAPID-PREVIA.py --check-files && "
                        "/system/bin/log -p i -t MapIDTermux M03SRC_" + token)
                cmd("shell", "input text " + shlex.quote(line.replace(" ", "%s")), timeout=30)
                cmd("shell", "input", "keyevent", "66")
                end = time.monotonic() + 90
                while time.monotonic() < end:
                    logs = cmd("logcat", "-b", "main", "-d", "-s", "MapIDTermux:I", "*:S")
                    if "M03SRC_" + token in logs and did_get.is_set():
                        print("M03_REAL_TERMUX_SOURCE_IMPORT_OK source_only=true sha_verified=true "
                              "storage_granted=false game_downloaded=false")
                        break
                    time.sleep(4)
                else:
                    raise ValueError("Termux did not confirm the source-only entry")
            finally:
                cmd("reverse", "--remove", listener)
                server.shutdown()
                worker.join(timeout=10)
        grant_and_install(cmd)

if __name__ == "__main__":
    need(os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
         os.getenv("RUNNER_OS") == "Linux" and os.getenv("GITHUB_REPOSITORY") == REPO and
         os.getenv("GITHUB_REF") == BRANCH and len(sys.argv) == 2, "disposable GitHub guest required")
    sdk = Path(os.environ.get("ANDROID_SDK_ROOT") or os.environ["ANDROID_HOME"]).resolve(strict=True)
    adb = Path(sys.argv[1]).resolve(strict=True)
    need(adb == (sdk/"platform-tools/adb").resolve(strict=True), "official host adb required")
    transfer(adb)
