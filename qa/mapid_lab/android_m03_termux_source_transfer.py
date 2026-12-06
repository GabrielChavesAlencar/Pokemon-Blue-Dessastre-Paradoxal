"""Send only the verified source-code bundle to the disposable Termux terminal."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import secrets
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import time

from android_m03_source_only_bundle import main as build_bundle

REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH = "refs/heads/qa/mapid-m03-source-bootstrap"
SERIAL = "emulator-5556"

def need(ok, message):
    if not ok:
        raise ValueError(message)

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
                        return
                    time.sleep(4)
                raise ValueError("Termux did not confirm the source-only entry")
            finally:
                cmd("reverse", "--remove", listener)
                server.shutdown()
                worker.join(timeout=10)

if __name__ == "__main__":
    need(os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
         os.getenv("RUNNER_OS") == "Linux" and os.getenv("GITHUB_REPOSITORY") == REPO and
         os.getenv("GITHUB_REF") == BRANCH and len(sys.argv) == 2, "disposable GitHub guest required")
    sdk = Path(os.environ.get("ANDROID_SDK_ROOT") or os.environ["ANDROID_HOME"]).resolve(strict=True)
    adb = Path(sys.argv[1]).resolve(strict=True)
    need(adb == (sdk/"platform-tools/adb").resolve(strict=True), "official host adb required")
    transfer(adb)
