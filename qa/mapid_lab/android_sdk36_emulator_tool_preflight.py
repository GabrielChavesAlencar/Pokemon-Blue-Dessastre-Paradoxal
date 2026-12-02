"""Resolve the missing official hosted Linux emulator and run only -accel-check."""
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

from android_linux_vendor_preflight import NoRedirect, PhaseError
from android_debian_loader_preflight import source_bytes
from android_sdk36_kvm_preflight import (BRANCH, CATALOG, MARKER, REPO,
                                         measured_acceleration, validate_catalog)


ROOT="https://dl.google.com/android/repository/"
TOOL_CATALOG=ROOT+"repository2-3.xml"
TOOL="emulator-linux_x64-16970787.zip"
SIZE=350068887
SHA1="5f7314368fc6c05c937f6991bb4106214dc389e7"
SHA256="a4405349d8a9c52136ab7861e5331dc40e85574bd91cb8889a298a2ff4c52e26"
ENTRIES=451
UNPACKED_SIZE=892942977
VERSION="37.3.10"


def exact_sdk_tool(data):
    tree=ET.fromstring(data)
    for row in tree.iter():
        row.tag=row.tag.rsplit("}",1)[-1]
    stable=[]
    for p in tree.iter("remotePackage"):
        if p.get("path")!="emulator":
            continue
        ch=p.find("channelRef")
        if ch is not None and ch.get("ref") not in ("channel-0","0"):
            continue
        rev=".".join(p.findtext("revision/"+k) or "" for k in ("major","minor","micro"))
        if p.find("revision/preview") is not None or rev!=VERSION:
            continue
        for row in p.findall("archives/archive"):
            if (row.findtext("host-os"),row.findtext("host-arch"))==("linux","x64"):
                stable.append((row.findtext("complete/url"),row.findtext("complete/size"),
                               row.findtext("complete/checksum")))
    if stable!=[(TOOL,str(SIZE),SHA1)]:
        raise PhaseError("official_linux_tool_catalog_pin_mismatch")
    return {"version":VERSION,"archive":TOOL,"archive_bytes":SIZE,
            "official_sha1":SHA1,"independent_sha256":SHA256}


def assert_kvm_device():
    meta=os.stat("/dev/kvm",follow_symlinks=False)
    if not stat.S_ISCHR(meta.st_mode):
        raise PhaseError("actual_kvm_character_device_missing")
    fd=os.open("/dev/kvm",os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        if fcntl.ioctl(fd,0xAE00)!=12:
            raise PhaseError("actual_kvm_api_version_changed")
    finally:
        os.close(fd)


def download(destination):
    url=ROOT+TOOL
    deadline=time.monotonic()+160
    total=0
    one=hashlib.sha1()
    two=hashlib.sha256()
    try:
        opener=urllib.request.build_opener(NoRedirect)
        with opener.open(url,timeout=24) as src, destination.open("xb") as out:
            if src.status!=200 or src.url!=url:
                raise PhaseError("official_emulator_download_origin_mismatch")
            while chunk:=src.read(1024*1024):
                if time.monotonic()>deadline:
                    raise PhaseError("official_emulator_download_deadline")
                total+=len(chunk)
                if total>SIZE:
                    raise PhaseError("official_emulator_download_exceeds_published_length")
                one.update(chunk)
                two.update(chunk)
                out.write(chunk)
    except urllib.error.HTTPError as err:
        raise PhaseError(f"official_emulator_download_http_{err.code}") from None
    except OSError:
        raise PhaseError("official_emulator_download_io_or_timeout") from None
    if (total,one.hexdigest(),two.hexdigest())!=(SIZE,SHA1,SHA256):
        raise PhaseError("official_emulator_archive_content_pin_mismatch")


def inspect_member(row):
    name=row.filename
    parts=name.rstrip("/").split("/")
    if (not parts or parts[0]!="emulator" or any(p in ("",".","..") for p in parts) or
            "\\" in name or "\x00" in name or row.flag_bits&1):
        raise PhaseError("official_emulator_zip_member_invalid")
    typ=stat.S_IFMT(row.external_attr>>16)
    if typ!=(stat.S_IFDIR if row.is_dir() else stat.S_IFREG):
        raise PhaseError("official_emulator_zip_member_type_unexpected")
    return PurePosixPath(*parts)


def unpack(archive,work):
    with zipfile.ZipFile(archive) as pkg:
        rows=pkg.infolist()
        if len(rows)!=ENTRIES or sum(row.file_size for row in rows)!=UNPACKED_SIZE:
            raise PhaseError("official_emulator_zip_inventory_changed")
        names=[inspect_member(row) for row in rows]
        if len(set(names))!=len(names):
            raise PhaseError("official_emulator_zip_duplicate")
        for row,name in zip(rows,names):
            dest=work.joinpath(*name.parts)
            if row.is_dir():
                dest.mkdir(mode=0o700,parents=True,exist_ok=True)
            else:
                dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
                with pkg.open(row) as source, dest.open("xb") as target:
                    shutil.copyfileobj(source,target,1024*1024)
                dest.chmod(0o700 if (row.external_attr>>16)&0o111 else 0o600)
    folder=work/"emulator"
    emulator=folder/"emulator"
    for command in (emulator,folder/"emulator-check"):
        if not command.is_file() or not os.access(command,os.X_OK):
            raise PhaseError("official_emulator_required_executable_missing")
    props=(folder/"source.properties").read_text(encoding="ascii").splitlines()
    if "Pkg.Revision="+VERSION not in props or "Pkg.BuildId=16970787" not in props:
        raise PhaseError("official_emulator_revision_properties_mismatch")
    return emulator


def run():
    if (os.getenv("GITHUB_ACTIONS")!="true" or os.getenv("RUNNER_OS")!="Linux"
            or os.getenv("GITHUB_REPOSITORY")!=REPO or os.getenv("GITHUB_REF")!=BRANCH
            or os.uname().machine!="x86_64" or os.geteuid()==0):
        raise PhaseError("disposable_hosted_unprivileged_x86_64_branch_required")
    base=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    report={"revision":os.environ["GITHUB_SHA"],"phase":"initial","marker":None,
            "sdk_image_downloaded":False,"guest_booted":False,"apk_installed":False}
    try:
        report["phase"]="official_android_sdk_catalog"
        report["image"]=validate_catalog(source_bytes(CATALOG,8_000_000))
        report["phase"]="official_emulator_linux_tool_catalog"
        report["emulator_tool"]=exact_sdk_tool(source_bytes(TOOL_CATALOG,12_000_000))
        report["phase"]="real_kvm_device_access_before_tool_download"
        assert_kvm_device()
        report["native_kvm_device_api_version"]=12
        with tempfile.TemporaryDirectory(prefix="mapid-w08-sdk-tool-",dir=base) as tmp:
            work=Path(tmp)
            report["phase"]="exact_official_emulator_tool_download"
            z=work/"tool.zip"
            download(z)
            report["phase"]="exact_sdk_tool_zip_inventory"
            emulator=unpack(z,work)
            z.unlink()
            report["phase"]="official_emulator_accel_check"
            report["acceleration"]=measured_acceleration(emulator)
        report.update({"phase":"complete","marker":MARKER})
        print(MARKER)
    except (PhaseError,OSError,ValueError,KeyError,ET.ParseError,zipfile.BadZipFile,subprocess.SubprocessError) as err:
        status=str(err) if isinstance(err,PhaseError) else type(err).__name__
        report["failure_class"]=status
        print("Official Android tool preflight stopped: "+report["phase"]+" / "+status)
    finally:
        with (base/"mapid-w08b-sdk-tool-kvm.json").open("x",encoding="utf-8") as output:
            json.dump(report,output,indent=2)
            output.write("\n")
    return int(report["marker"]!=MARKER)


if __name__=="__main__":
    raise SystemExit(run())
