"""Scoped read-only scan of the exact signed public RPG Maker plugin.

No APK is installed, loaded, run, modified or exported. Libraries are read
and (only for static nm) addressed by anonymous in-memory file descriptors.
Table hits do not prove active runtime mapping or effective guest settings.
"""
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import zipfile

import android_m03_guest_public_pair as signed_pair
from android_apk_preflight import PAIR, file_hash


BRANCH = "refs/heads/qa/mapid-m03-pause-static"
REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
# Ordered default keyboard table shape from public mkxp/mkxp-z, searched as
# an explicit whole byte pattern in the authenticated binary, not assumed.
RGSS_DEFAULT = (
    (80,4), (79,6), (82,8), (81,2), (44,13), (40,13), (41,12), (98,12),
    (225,11), (27,12), (7,16), (20,17), (26,18), (4,14), (22,15),
)
# SDL2 Android keycode sequence index 54..63 from AKEYCODE_Z onward.
SDL_ANDROID_54 = (29,54,55,226,230,225,229,43,44,0)
SYMBOL_NAMES = (
    "Java_org_libsdl_app_SDLActivity_onNativeKeyDown",
    "Java_org_libsdl_app_SDLActivity_nativeKeyDown",
    "Android_OnKeyDown(", "genDefaultBindings(", "loadBindings(",
)
CLASSES = (
    "cyou.joiplay.runtime.rpgmaker.MainActivity",
    "org.libsdl.app.SDLActivity", "org.libsdl.app.SDLSurface",
    "org.libsdl.app.SDLInputConnection",
    "org.libsdl.app.HIDDeviceManager",
)
CONFIG_NAME = re.compile(r"assets/[A-Za-z0-9_. /-]{1,175}\.(?:ini|cfg|conf|json|xml|txt|rb)", re.I)
HEX_LABEL = re.compile(r"lib/x86_64/[A-Za-z0-9_.+-]{1,80}\.so")


def rows(blob, needle):
    starts = []
    offset = -1
    for _ in range(3):
        offset = blob.find(needle, offset+1)
        if offset < 0:
            break
        starts.append(offset)
    return starts


def run_cmd(argv, timeout=25, *, fd=None):
    kwargs = {"pass_fds": (fd,)} if fd is not None else {}
    try:
        p = subprocess.run(argv, capture_output=True, timeout=timeout, check=False, **kwargs)
    except (OSError, subprocess.SubprocessError):
        return None
    return p.stdout.decode("utf-8", "replace") if p.returncode == 0 and len(p.stdout) <= 2_000_000 else None


def dex(analyzer, apk):
    report = {}
    for name in CLASSES:
        lines = run_cmd([analyzer, "dex", "code", "--class", name, str(apk)])
        if lines is None:
            report[name] = {"inspectable": False}
            continue
        report[name] = {
            "inspectable": True,
            "dispatch_key_event": bool(re.search(r"\bdispatchKeyEvent\b", lines)),
            "key_down": bool(re.search(r"\bonKeyDown\b|\bhandleKeyEvent\b", lines)),
            "framework_key_code_read": "->getKeyCode()I" in lines,
            "sdl_key_down_call": "->onNativeKeyDown(I)V" in lines or "->nativeKeyDown(I)V" in lines,
            "joiplay_optional_remap_filename": "joiplay_mappings.txt" in lines,
            "key_mapping_configuration": "keyMapping" in lines,
        }
    return report


def exact_member(zf, info, limit):
    if not 0 < info.file_size <= limit or info.flag_bits & 1:
        raise ValueError("unexpected signed APK member size/type")
    with zf.open(info, "r") as f:
        raw = f.read(limit+1)
    if len(raw) != info.file_size:
        raise ValueError("signed APK member read did not match expected size")
    return raw


def native(zf, info):
    data = exact_member(zf, info, 85 * 1024 * 1024)
    if data[:6] != b"\x7fELF\x02\x01" or data[18:20] != b"\x3e\x00":
        raise ValueError("non-x86_64 ELF in x86_64 section")
    sdl = struct.pack("<10I", *SDL_ANDROID_54)
    rgss = struct.pack("<30I", *(x for pair in RGSS_DEFAULT for x in pair))
    fd = os.memfd_create("rpgmaker-static-symbol-table", os.MFD_CLOEXEC)
    try:
        with os.fdopen(os.dup(fd), "wb") as output:
            output.write(data)
        listing = run_cmd(["/usr/bin/nm", "-D", "-C", f"/proc/self/fd/{fd}"], fd=fd)
    finally:
        os.close(fd)
    return {
        "sdl_android_keymap_54_through_63": rows(data, sdl),
        "rgss_default_15_pair_keyboard_table": rows(data, rgss),
        "named_symbols": [s for s in SYMBOL_NAMES if listing and s in listing],
        "key_mapping_literal": b"keyMapping" in data,
        "custom_binding_file_literal": b"keybindings.mkxp" in data,
    }


def config(zf, info):
    text = exact_member(zf, info, 384_000).decode("utf-8", "replace")
    return {
        "has_exact_shift_to_rgss_a_directive": bool(re.search(
            r"(?mi)^\s*(?:KEYCODE_SHIFT_LEFT|SDL_SCANCODE_LSHIFT)\s*[:=,]\s*(?:Input::A|RGSS_A)\s*$", text
        )),
        "has_keyboard_profile_directive": bool(re.search(
            r"(?mi)^\s*(?:keyMapping|customDataPath|commonDataPath|rgssVersion)\s*=", text
        )),
    }


def main():
    required = {"GITHUB_ACTIONS":"true", "RUNNER_OS":"Linux", "RUNNER_ENVIRONMENT":"github-hosted",
                "GITHUB_REPOSITORY":REPO, "GITHUB_REF":BRANCH}
    if any(os.getenv(k) != v for k,v in required.items()) or os.geteuid() == 0:
        raise ValueError("dedicated hosted non-root static audit required")
    sdk = Path(os.environ.get("ANDROID_SDK_ROOT") or os.environ["ANDROID_HOME"]).resolve(strict=True)
    analyzer = sdk / "cmdline-tools/latest/bin/apkanalyzer"
    if not analyzer.is_file():
        raise ValueError("standard Android SDK apkanalyzer unavailable")

    # Reuse the already verified public import in this separately restricted,
    # read-only branch; preserve all source verification and signer checks.
    signed_pair.BRANCH = BRANCH
    signed_pair.run()
    apk = Path(os.environ["RUNNER_TEMP"]) / "m03-guest-official-copy/output/rpgmaker.apk"
    if not apk.is_file() or apk.is_symlink() or file_hash(apk) != PAIR["rpgmaker"][3]:
        raise ValueError("signed APK mismatch")
    try:
        with zipfile.ZipFile(apk) as zf:
            items = zf.infolist()
            if len(items) > 8000 or len({i.filename for i in items}) != len(items):
                raise ValueError("signed APK inventory unexpected")
            libs = [i for i in items if HEX_LABEL.fullmatch(i.filename)]
            conf = [i for i in items if CONFIG_NAME.fullmatch(i.filename) and i.file_size <= 384_000
                    and re.search(r"input|keyboard|keymap|mkxp|sdl|mapping", i.filename, re.I)]
            if not 1 <= len(libs) <= 40 or len(conf) > 40:
                raise ValueError("outside bounded static scan")
            print("M03_PAUSE_STATIC " + json.dumps({
                "apk_version": "1.22.00", "package": PAIR["rpgmaker"][0], "apk_sha256": PAIR["rpgmaker"][3],
                "x86_64": {i.filename: native(zf,i) for i in libs},
                "key_config_assets": {i.filename: config(zf,i) for i in conf},
                "dex": dex(str(analyzer),apk),
                "apk_executed": False, "emulator_started": False, "live_pause_unverified": True,
            }, sort_keys=True), flush=True)
    finally:
        for file in apk.parent.glob("*.apk"):
            if file.is_file() and not file.is_symlink():
                file.unlink()


if __name__ == "__main__":
    main()
