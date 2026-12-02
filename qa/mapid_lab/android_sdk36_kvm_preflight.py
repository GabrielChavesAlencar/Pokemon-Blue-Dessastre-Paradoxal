"""Verify the official pinned image catalogue and host KVM without booting."""
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import xml.etree.ElementTree as ET

from android_debian_loader_preflight import REPO, BRANCH, PhaseError, source_bytes


CATALOG="https://dl.google.com/android/repository/sys-img/google_apis/sys-img2-3.xml"
PACKAGE="system-images;android-36.1;google_apis;x86_64"
ARCHIVE="x86_64-36.1_r04.zip"
BYTES=1960532087
SHA1="15261872d5f0ae4b5728faefd0380d51b61a5b23"
MARKER="MAPID_W08B_ANDROID36_X86_64_CATALOG_AND_KVM_READY"


def validate_catalog(data):
    root=ET.fromstring(data)
    for element in root.iter():
        element.tag=element.tag.rsplit("}",1)[-1]
    rows=[x for x in root.iter("remotePackage") if x.get("path")==PACKAGE]
    if len(rows)!=1:
        raise PhaseError("exact_official_android_catalog_row_not_unique")
    p=rows[0]
    channel=p.find("channelRef")
    details=p.find("type-details")
    if ((channel is not None and channel.get("ref") not in ("channel-0","0")) or
            p.findtext("revision/major")!="4" or details is None or
            details.findtext("abi")!="x86_64"):
        raise PhaseError("official_android_catalog_revision_channel_or_abi_changed")
    expected=[]
    for row in p.findall("archives/archive/complete"):
        if row.findtext("url")==ARCHIVE:
            expected.append((row.findtext("size"),row.findtext("checksum")))
    if expected!=[(str(BYTES),SHA1)]:
        raise PhaseError("official_android_catalog_archive_pin_changed")
    return {"package":PACKAGE,"revision":4,"abi":"x86_64",
            "archive":ARCHIVE,"published_bytes":BYTES,"published_checksum_sha1":SHA1}


def measured_acceleration(emu):
    status=os.stat("/dev/kvm")
    if not stat.S_ISCHR(status.st_mode):
        raise PhaseError("actual_kvm_character_device_missing")
    fd=os.open("/dev/kvm",os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        api=fcntl.ioctl(fd,0xAE00)
    finally:
        os.close(fd)
    if api!=12:
        raise PhaseError("actual_kvm_api_version_changed")
    p=subprocess.run([str(emu),"-accel-check"],timeout=12,capture_output=True,text=True)
    output=p.stdout+"\n"+p.stderr
    if p.returncode or not re.search(r"(?im)^KVM(?: *\([^\r\n)]+\))? +is installed and usable[. \t]*$",output):
        raise PhaseError("official_emulator_acceleration_check_refused")
    return {"kernel_kvm_api_version":api,"official_acceleration_check_verified":True}


def run():
    if (os.getenv("GITHUB_ACTIONS")!="true" or os.getenv("RUNNER_OS")!="Linux"
            or os.getenv("GITHUB_REPOSITORY")!=REPO or os.getenv("GITHUB_REF")!=BRANCH
            or os.uname().machine!="x86_64"):
        raise PhaseError("disposable_hosted_branch_required")
    base=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    report={"revision":os.environ["GITHUB_SHA"],"phase":"initial","marker":None,
            "sdk_image_downloaded":False,"guest_booted":False,"apk_installed":False}
    try:
        report["phase"]="official_android_sdk_catalog"
        report["image"]=validate_catalog(source_bytes(CATALOG,8_000_000))
        report["phase"]="official_android_emulator_local_tool"
        sdk=Path(os.environ.get("ANDROID_SDK_ROOT") or os.environ["ANDROID_HOME"]).resolve(strict=True)
        emulator=sdk/"emulator"/"emulator"
        if not emulator.is_file():
            raise PhaseError("preinstalled_official_emulator_absent")
        props=(sdk/"emulator"/"source.properties").read_text(encoding="ascii",errors="replace")
        ver=re.search(r"(?m)^Pkg.Revision[ \t]*=[ \t]*([0-9]+)\.([0-9]+)\.([0-9]+)[ \t]*$",props)
        if not ver or tuple(map(int,ver.groups()))<(35,4,9):
            raise PhaseError("official_emulator_revision_below_pinned_minimum")
        report["emulator_version"]=".".join(ver.groups())
        report["phase"]="actually_usable_kvm"
        report["acceleration"]=measured_acceleration(emulator)
        report.update({"phase":"complete","marker":MARKER})
        print(MARKER)
    except (PhaseError,OSError,KeyError,ValueError,ET.ParseError,subprocess.SubprocessError) as err:
        code=str(err) if isinstance(err,PhaseError) else type(err).__name__
        report["failure_class"]=code
        print("Android SDK/KVM stopped: "+report["phase"]+" / "+code)
    finally:
        with (base/"mapid-w08b-android36-kvm.json").open("x",encoding="utf-8") as output:
            json.dump(report,output,indent=2)
            output.write("\n")
    return int(report["marker"]!=MARKER)


if __name__=="__main__":
    raise SystemExit(run())
