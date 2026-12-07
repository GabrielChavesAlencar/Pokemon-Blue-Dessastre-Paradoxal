"""QA-only first Lab entry on the already-open disposable JoiPlay guest.

No CLI, movement, save, file transfer, or permission dialog handling.
The caller must have witnessed normal Termux-source installation and menu on
this very guest. An error is final for this attempt; never retry a key.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import os
import json
import re
import subprocess
import time


REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
REF = "refs/heads/qa/mapid-m03-source-bootstrap"
SERIAL = "emulator-5556"
APP = "cyou.joiplay.joiplay"
RPG = "cyou.joiplay.runtime.rpgmaker"
WINDOW = RPG + "/.MainActivity"
WINDOW_LONG = RPG + "/" + RPG + ".MainActivity"
ROOT_RE = re.compile(r"/storage/emulated/0/Download/(BlueMapID-Android-Preview-([a-f0-9]{24}))")
INSTALL_PREFIX = "M03_TERMUX_INSTALL_TRACE M03_TERMUX_PREVIEW_SOURCE_INSTALLED ruby_required=false release=false root="
FIXTURES = {
    "Data/Map10000.rxdata": "dd63b48e1dca65d0c571b7f5d1ebbcd3284e40d9bae7781eab96d3019d0e533e",
    "Data/MapInfos.rxdata": "e2d53858282a6177e4d7ac7819a0f29a71aef35e815746eb3abe711927c4a2e6",
}


class StageRefused(RuntimeError):
    """No further input is authorized for this invocation."""


def _need(ok, explanation):
    if not ok:
        raise StageRefused(explanation)


def _gate(env, adb):
    required = {
        "GITHUB_ACTIONS": "true",
        "RUNNER_ENVIRONMENT": "github-hosted",
        "RUNNER_OS": "Linux",
        "GITHUB_REPOSITORY": REPO,
        "GITHUB_REF": REF,
        "M03_DISPOSABLE_TERMUX_JOIPLAY": "yes",
        "M03_ALLOW_DISPOSABLE_LAB_START": "yes",
    }
    _need(all(env.get(k) == v for k, v in required.items()), "disposable Lab-start opt-in/runner missing")
    _need(not env.get("M03_QA_TITLE_TRACE_TOKEN") and not env.get("ANDROID_SERIAL"), "diagnostic or alternate device refused")
    sdk_env = env.get("ANDROID_SDK_ROOT") or env.get("ANDROID_HOME")
    _need(bool(sdk_env), "official Android SDK missing")
    target = (Path(sdk_env) / "platform-tools" / "adb").resolve(strict=True)
    _need(isinstance(adb, Path) and adb == target and target.is_file(), "official adb path required")


def _install_root(root, receipt):
    m = ROOT_RE.fullmatch(root) if type(root) is str else None
    _need(m is not None and type(receipt) is str and receipt == INSTALL_PREFIX + m[1],
          "exact current Termux installation receipt required")
    return m[2]


def _in_runtime(activities, windows):
    resumed = re.findall(r"(?m)^\s*(?:topResumedActivity|mResumedActivity)\b[^\n]*?"
                         r" ([A-Za-z0-9_.]+/[.$A-Za-z0-9_]+)(?:[ }]|$)", activities)
    # Current focus is stronger than a list of recent/resumed activities alone:
    # deny the Android keyboard, dialogs in other packages, and the launcher.
    focused = re.findall(r"(?m)^\s*mCurrentFocus=Window\{[0-9a-f]+ u0 "
                         r"([A-Za-z0-9_.]+/[.$A-Za-z0-9_]+)\}\s*$", windows)
    allowed = {WINDOW, WINDOW_LONG}
    return bool(resumed) and len(focused) == 1 and set(resumed) <= allowed and focused[0] in allowed


def _assets(folder, pins):
    top = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    directory = top / folder
    _need(directory.resolve(strict=True) == directory and directory.is_dir(), "unexpected Lab QA asset root")
    result = []
    for relative, maximum in pins:
        item = directory / relative
        _need(item.is_file() and item.resolve() == item and 1 <= item.stat().st_size <= maximum,
              "unrecognized Lab QA asset path or size")
        with item.open("rb") as handle:
            raw = handle.read(maximum+1)
        _need(1 <= len(raw) <= maximum, "Lab QA asset exceeded its bound")
        result.append(raw)
    return result


class _Guest:
    def __init__(self, adb, root, nonce):
        self.adb = adb
        self.root = root
        self.nonce = nonce
        self.attempted_keys = []

    def _run(self, args, *, target=True, timeout=12):
        prefix = [str(self.adb), "-s", SERIAL] if target else [str(self.adb)]
        try:
            return subprocess.run(prefix + list(args), capture_output=True,
                                  timeout=timeout, check=True).stdout
        except (subprocess.SubprocessError, OSError) as error:
            raise StageRefused("disposable guest command unavailable; no retry") from error

    def sh(self, *args):
        return self._run(("shell",) + args).decode("utf-8", errors="replace").strip()

    def identify(self):
        rows = self._run(("devices",), target=False).decode("ascii", errors="replace").splitlines()
        _need(rows[0:1] == ["List of devices attached"] and
              [r for r in rows[1:] if r.strip()] == [SERIAL + "\tdevice"], "unique disposable emulator required")
        _need(self.sh("getprop", "ro.kernel.qemu") == "1" and
              self.sh("getprop", "sys.boot_completed") == "1" and
              self.sh("getprop", "ro.build.version.sdk") == "35", "expected booted Android 15 emulator")
        packages = self.sh("pm", "list", "packages", "-3").splitlines()
        _need(sorted(packages) == sorted("package:" + p for p in (APP, RPG, "com.termux")),
              "unexpected guest packages")
        self.pristine()
        for relative, expected in FIXTURES.items():
            item = self.root + "/" + relative
            self.sh("test", "-f", item)
            self.sh("test", "!", "-L", item)
            _need(self.sh("sha256sum", item).split()[0:1] == [expected], "fixture digest mismatch")
        try:
            help_result = subprocess.run(
                [str(self.adb), "-s", SERIAL, "shell", "cmd", "input", "help"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=8, check=False,
            )
        except (subprocess.SubprocessError, OSError) as error:
            raise StageRefused("input capability could not be verified") from error
        _need(b"--duration" in help_result.stdout, "exact supported held keyboard input required")

    def pristine(self):
        for item in (self.root, self.root + "/Data", self.root + "/MapID-Preview-Saves"):
            self.sh("test", "-d", item)
            self.sh("test", "!", "-L", item)
        for item in (self.root + "/Game.exe", self.root + "/mapid-preview-owner"):
            self.sh("test", "-f", item)
            self.sh("test", "!", "-L", item)
        owner = self.root + "/mapid-preview-owner"
        _need(self.sh("wc", "-c", owner).split()[0:1] in (["24"], ["25"]), "bad owner marker size")
        _need(self.sh("cat", owner) == self.nonce, "Termux owner marker mismatch")
        _need(self.sh("ls", "-A", self.root + "/MapID-Preview-Saves") == "", "disposable save directory must remain empty")

    def focus(self):
        top = self.sh("dumpsys", "activity", "activities")
        # Android 15 reports per-display mCurrentFocus in its display dump.
        # 'window windows' can list windows without reporting active display focus.
        windows = self.sh("dumpsys", "window", "displays")
        if "mCurrentFocus=" not in windows:
            windows = self.sh("dumpsys", "window")
        ok = _in_runtime(top, windows)
        if not ok:
            matches = re.findall(r"(?m)^\s*mCurrentFocus=[^\n]{0,160}", windows)
            activity = re.findall(r"(?m)^\s*(?:topResumedActivity|mResumedActivity)\b[^\n]{0,160}", top)
            components = [re.findall(r"[A-Za-z0-9_.]+/[.$A-Za-z0-9_]+", line) for line in matches[:4]]
            resumed = [re.findall(r"[A-Za-z0-9_.]+/[.$A-Za-z0-9_]+", line) for line in activity[:4]]
            print("M03_LAB_FOCUS_REFUSAL " + json.dumps({
                "focus_records": len(matches), "focus": components, "resumed": resumed, "no_key":True
            }), flush=True)
        _need(ok, "exact JoiPlay RPG MainActivity must own focus")

    def frame(self):
        self.focus()
        raw = self._run(("exec-out", "screencap", "-p"), timeout=8)
        _need(0 < len(raw) <= 1500000 and raw.startswith(b"\x89PNG\r\n\x1a\n"),
              "invalid disposable game screenshot")
        self.focus()
        return raw

    def key(self, key):
        # Hard-enforced allowlist AND ordering. Mark attempted before sending,
        # so a failed call cannot be retried using this instance.
        permitted = ((20,) if not self.attempted_keys else
                     (66,) if self.attempted_keys == [20] else ())
        _need(key in permitted, "unexpected, duplicate or unsequenced keyboard input")
        self.pristine()
        self.focus()
        self.attempted_keys.append(key)
        self.sh("input", "keyboard", "keyevent", "--duration", "180", str(key))


@dataclass(frozen=True)
class LabSpawnReceipt:
    initial_menu_sha256: str
    selected_menu_sha256: str
    first_lab_sha256: str
    second_lab_sha256: str
    calibrated_viewport: tuple
    label_method: str
    layout: str
    x: int
    y: int


def _ocr(crop):
    try:
        found = subprocess.run(["/usr/bin/tesseract", "stdin", "stdout", "--psm", "7", "-l", "eng"],
                               input=crop, capture_output=True, check=True, timeout=7)
        return found.stdout.decode("utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return ""


def _observe(guest, menu, literal, lab, initial, witnessed, *, sleep=time.sleep, read_label=_ocr):
    viewport = menu.calibrate_first(initial, witnessed_viewport=witnessed)
    _need(viewport is not None, "full initial menu viewport not witnessed")
    _need(guest.frame() == initial, "initial menu changed before Down")
    guest.key(20)
    selected = None
    method = None
    for _ in range(6):
        sleep(1.0)
        current = guest.frame()
        swap = menu.swapped(initial, current, witnessed_viewport=viewport)
        if swap is None:
            continue
        if literal.matches(swap):
            method = "pinned_literal_glyphs"
        elif swap.confirms_label(read_label(swap.label_crop_png)):
            method = "strict_second_row_ocr"
        if method is not None:
            selected = current
            break
    _need(selected is not None, "full second-row swap and exact Lab preview label not both witnessed")
    _need(guest.frame() == selected, "selected menu changed before Enter")
    guest.key(66)

    previous = None
    for _ in range(10):
        sleep(1.5)
        frame = guest.frame()
        obs = lab.observe(frame, viewport)
        if (obs is None or (obs.x, obs.y) != (10, 6) or not obs.east_visible or obs.west_visible or
                obs.layout not in ("first-layout", "first-or-intermediate")):
            previous = None
            continue
        if previous is not None and obs == previous[0]:
            guest.pristine()
            return LabSpawnReceipt(sha256(initial).hexdigest(), sha256(selected).hexdigest(),
                                   sha256(previous[1]).hexdigest(), sha256(frame).hexdigest(),
                                   viewport, method, obs.layout, obs.x, obs.y)
        previous = (obs, frame)
    raise StageRefused("no pair of matching first Lab spawn geometry witnesses; no retry or movement")


def verify_lab_start(adb: Path, termux_root: str, install_receipt_line: str,
                     normal_menu_png: bytes, *, witnessed_viewport=None) -> LabSpawnReceipt:
    """Guarded entry only; caller owns the already-witnessed normal menu session."""
    _gate(os.environ, adb)
    nonce = _install_root(termux_root, install_receipt_line)
    if type(normal_menu_png) is not bytes or not 0 < len(normal_menu_png) <= 1500000:
        raise StageRefused("invalid parent menu witness")
    from qa.mapid_lab.android_m03_selection_visual import ATLAS, BG, LiteralPreviewGlyphs, SelectionVisual
    from qa.mapid_lab.android_m03_fixture_visual import FLOOR, RED, TREE, FixtureVisual

    menu = SelectionVisual(*_assets("m03-termux-title-assets", [(BG[0], 20000), (ATLAS[0], 20000)]))
    font, *world = _assets("m03-lab-input-assets", [("Fonts/power green.ttf", 30000)] +
                          [(p[0], p[3]) for p in (TREE, RED, FLOOR)])
    literal = LiteralPreviewGlyphs(menu, font)
    lab = FixtureVisual(*world)
    guest = _Guest(adb, termux_root, nonce)
    guest.identify()
    return _observe(guest, menu, literal, lab, normal_menu_png, witnessed_viewport)
