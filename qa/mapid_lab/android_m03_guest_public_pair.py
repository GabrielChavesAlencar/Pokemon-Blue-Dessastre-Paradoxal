"""Prepare the publisher's signed pair only in a disposable runner.

Reuses verified public acquisition. No Library files, APK export, accounts,
app policy prompts, phone access, or game execution are allowed.
"""
import os
from pathlib import Path
import stat

import android_debian_public_pair as pair
from android_apk_preflight import BUILD_TOOLS_FILES, PAIR, file_hash, libs

BRANCH = "refs/heads/qa/mapid-m03-source-bootstrap"

def need(ok, message):
    if not ok:
        raise ValueError(message)

def run():
    need(os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_OS") == "Linux" and
         os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and os.getenv("GITHUB_REF") == BRANCH and
         os.getenv("GITHUB_REPOSITORY") == pair.REPO and os.uname().machine == "x86_64" and os.geteuid() != 0,
         "only the dedicated public GitHub runner can acquire the guest APKs")
    base = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    work = base / "m03-guest-official-copy"
    work.mkdir(mode=0o700)
    sdk = Path(os.environ.get("ANDROID_SDK_ROOT") or os.environ["ANDROID_HOME"]).resolve(strict=True)
    jar = sdk / "build-tools/36.0.0/lib/apksigner.jar"
    need(jar.is_file() and file_hash(jar) == BUILD_TOOLS_FILES["lib/apksigner.jar"],
         "pinned Android signature tool unavailable")
    report = {}
    deb = pair.debian.official_deb(work, report)
    need(report.get("vendor_package") == pair.PACKAGE, "public transport carrier differs")
    deps = pair.debian.depends_metadata(deb)
    bins = pair.debian.extract_members(deb, work, report)
    pair.check_carrier(report)
    deb.unlink()
    output = work / "output"
    output.mkdir(mode=0o700)
    pair.container_copy(work, bins, output, deps, report)
    need({p.name for p in output.iterdir()} == {"joiplay.apk", "rpgmaker.apk"}, "unexpected public APK files")
    for label, (_, expected_size) in pair.acq.SOURCES.items():
        _, _, _, expected = PAIR[label]
        p = output / (label + ".apk")
        st = p.lstat()
        need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_size == expected_size and
             file_hash(p) == expected, "public APK hash or size differs")
        pair.acq.verified_release(jar, p, label)
        # ELF internals were already independently reviewed; confirm ABI on these exact bytes again.
        import zipfile
        with zipfile.ZipFile(p) as archive:
            need(any(n.startswith("lib/x86_64/") and n.endswith(".so") for n in archive.namelist()),
                 "x86_64 not present")
    print("M03_GUEST_OFFICIAL_PAIR_IN_RUNNER_OK signatures=2 x86_64=true exported=false")

if __name__ == "__main__":
    run()
