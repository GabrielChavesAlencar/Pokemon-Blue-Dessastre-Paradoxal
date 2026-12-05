"""Attempt one isolated Android boot with the official software emulator.

Never open /dev/kvm, change host permissions, install an APK or run the game.
This check reports guest readiness, not JoiPlay certification.
"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

from android_debian_loader_preflight import REPO, PhaseError, source_bytes
from android_sdk36_kvm_preflight import CATALOG, PACKAGE, validate_catalog
from android_sdk36_emulator_tool_preflight import TOOL_CATALOG, exact_sdk_tool, download, unpack

BRANCH = "refs/heads/qa/mapid-m03-joiplay-pilot-source"
IMAGE_REL = Path("system-images/android-36.1/google_apis/x86_64")
AVD = "blue_m03_disposable"
SERIAL = "emulator-5580"


def need(ok, reason):
    if not ok:
        raise PhaseError(reason)


def run():
    need(os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_OS") == "Linux"
         and os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") == BRANCH
         and os.uname().machine == "x86_64" and os.geteuid() != 0, "wrong_runner")
    temp = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stage = "official_catalog"
    try:
        image = validate_catalog(source_bytes(CATALOG, 8_000_000))
        exact_sdk_tool(source_bytes(TOOL_CATALOG, 12_000_000))
        need(shutil.disk_usage(temp).free > 11 * 1024**3, "insufficient_runner_disk")
        with tempfile.TemporaryDirectory(prefix="mapid-m03-guest-", dir=temp) as name:
            work = Path(name)
            system_sdk = Path(os.environ.get("ANDROID_HOME") or os.environ["ANDROID_SDK_ROOT"]).resolve(strict=True)
            manager = shutil.which("sdkmanager")
            avdmanager = shutil.which("avdmanager")
            if not (manager and avdmanager):
                tools = system_sdk / "cmdline-tools/latest/bin"
                manager, avdmanager = tools / "sdkmanager", tools / "avdmanager"
            adb = system_sdk / "platform-tools/adb"
            need(all(Path(cmd).is_file() and os.access(cmd, os.X_OK)
                     for cmd in (manager, avdmanager, adb)), "android_cli_missing")
            sdk, home, avdhome, console = (work / d for d in ("sdk", "home", "avd", "log"))
            for p in (sdk, home, avdhome, console):
                p.mkdir(mode=0o700)
            licenses = system_sdk / "licenses"
            need(licenses.is_dir(), "runner_sdk_license_not_provisioned")
            shutil.copytree(licenses, sdk / "licenses")
            shutil.copytree(system_sdk / "platform-tools", sdk / "platform-tools")
            adb = sdk / "platform-tools/adb"
            env = dict(os.environ, HOME=str(home), ANDROID_PREFS_ROOT=str(home),
                       ANDROID_USER_HOME=str(home), ANDROID_EMULATOR_HOME=str(home),
                       ANDROID_AVD_HOME=str(avdhome), ANDROID_HOME=str(sdk), ANDROID_SDK_ROOT=str(sdk))
            stage = "official_image_install"
            subprocess.run([str(manager), "--sdk_root=" + str(sdk), PACKAGE],
                           check=True, timeout=250, stdin=subprocess.DEVNULL, env=env)
            props = (sdk / IMAGE_REL / "source.properties").read_text(encoding="utf8")
            need(re.search(r"(?m)^Pkg\.Revision\s*=\s*4\s*$", props) and
                 re.search(r"(?m)^SystemImage\.Abi\s*=\s*x86_64\s*$", props),
                 "installed_image_revision_or_abi_mismatch")
            print("MAPID_M03_GUEST_IMAGE_READY package=" + image["package"], flush=True)

            stage = "verified_emulator_download"
            pack = work / "tool.zip"
            download(pack)
            tool_root = work / "verified-tool"
            tool_root.mkdir(mode=0o700)
            emulator = unpack(pack, tool_root)
            pack.unlink()
            stage = "avd_local_config"
            # Follow the AOSP tools/base bazel/avd launcher model, using only
            # this runner's dedicated AVD and the already verified system image.
            # The official minor-API package has already been pinned by
            # catalog, install path, revision and ABI. Some packages use a
            # different API property name. Measure the API again inside Android.
            api_rows = [line.partition("=")[2].strip() for line in props.splitlines()
                        if line.partition("=")[0].strip() == "AndroidVersion.ApiLevel"]
            need(len(api_rows) <= 1 and all(v in {"36", "36.1"} for v in api_rows), "unsupported_avd_api")
            avd_dir = avdhome / (AVD + ".avd")
            avd_dir.mkdir(mode=0o700)
            root_config = {"avd.ini.encoding": "UTF-8", "path": str(avd_dir), "target": "android-36"}
            config = {
                "abi.type": "x86_64", "hw.cpu.arch": "x86_64", "PlayStore.enabled": "false",
                "avd.ini.encoding": "UTF-8", "image.sysdir.1": str(sdk / IMAGE_REL) + "/",
                "hw.lcd.width": "720", "hw.lcd.height": "1280", "hw.lcd.density": "320",
                "hw.mainKeys": "no", "hw.sdCard": "no", "disk.dataPartition.size": "4G",
            }
            for dest, values in ((avdhome / (AVD + ".ini"), root_config),
                                 (avd_dir / "config.ini", config)):
                with dest.open("x", encoding="utf8") as fh:
                    fh.writelines(f"{k}={v}\n" for k, v in values.items())
            available = subprocess.check_output([str(emulator), "-list-avds"], env=env, timeout=25, text=True)
            need(available.splitlines().count(AVD) == 1, "emulator_did_not_find_local_avd")
            print("MAPID_M03_LOCAL_AVD_CONFIGURED", flush=True)
            known = subprocess.check_output([str(adb), "devices"], env=env, text=True, timeout=20)
            need(len(known.strip().splitlines()) == 1, "runner_already_has_android_device")
            stage = "software_guest_boot"
            path = console / "emulator.log"
            with path.open("wb") as log:
                handle = subprocess.Popen([str(emulator), "@" + AVD, "-port", "5580",
                    "-accel", "off", "-no-metrics", "-no-snapshot", "-no-window", "-no-audio",
                    "-no-boot-anim", "-gpu", "swiftshader_indirect", "-memory", "3072"],
                    env=dict(env, ANDROID_I_WANT_MY_TCG="yes"), stdin=subprocess.DEVNULL,
                    stdout=log, stderr=subprocess.STDOUT)
                try:
                    end = time.monotonic() + 360
                    while time.monotonic() < end:
                        if handle.poll() is not None:
                            raise PhaseError("emulator_exited_during_software_boot")
                        try:
                            status = subprocess.run([str(adb), "-s", SERIAL, "shell",
                                      "getprop", "sys.boot_completed"],
                                      env=env, capture_output=True, text=True, timeout=10)
                            if status.returncode == 0 and status.stdout.strip() == "1":
                                abi = subprocess.check_output([str(adb), "-s", SERIAL, "shell",
                                      "getprop", "ro.product.cpu.abi"], env=env, text=True, timeout=10).strip()
                                api = subprocess.check_output([str(adb), "-s", SERIAL, "shell",
                                      "getprop", "ro.build.version.sdk"], env=env, text=True, timeout=10).strip()
                                need(abi == "x86_64" and api in {"36", "36.1"}, "guest_abi_or_api_mismatch")
                                print("MAPID_M03_SOFTWARE_GUEST_READY abi=x86_64 apps_installed=false joiplay_native=false",
                                      flush=True)
                                return
                        except subprocess.TimeoutExpired:
                            pass
                        time.sleep(5)
                    raise PhaseError("software_guest_timed_out")
                finally:
                    if handle.poll() is None:
                        handle.terminate()
                        try:
                            handle.wait(timeout=15)
                        except subprocess.TimeoutExpired:
                            handle.kill()
                            handle.wait(timeout=5)
                    raw = path.read_bytes()[-7000:].decode("utf8", "replace")
                    for line in raw.splitlines()[-20:]:
                        # Print bounded diagnostic text only, never a GitHub workflow command.
                        print("emulator: " + line.replace("\x1b", ""))
    except (PhaseError, KeyError, OSError, ValueError, subprocess.SubprocessError) as err:
        print(f"MAPID_M03_SOFTWARE_GUEST_NOT_READY stage={stage} reason={err!s}", flush=True)
        raise SystemExit(2) from None


if __name__ == "__main__":
    run()
