"""Acquire exactly two approved public APKs in the validated Debian 13 runtime."""
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time

import android_debian_loader_preflight as debian
import android_linux_apk_acquire as acq
from android_linux_vendor_preflight import PhaseError, hash_match
from android_apk_preflight import BUILD_TOOLS_FILES, PAIR, file_hash


REPO=acq.REPO
BRANCH=acq.BRANCH
PROVENANCE_SHA="9d9aa18068fc64160b754edd78c585dfb52223c9"
PROVENANCE_RUN=46777014127
PACKAGE={"version":"2.7.1-1.1","bytes":21433888,
         "sha256":"c5eac2e35031701bee220d0d95e9be87cef15d86fd525e0fadb668e11e3162bc"}
ELFS={
    "usr/bin/mega-cmd-server":{"bytes":45406824,
                              "sha256":"6bbb8b5a50641f48ea91c41f3f494c84a1160d644a634f898d039f52c36e2844"},
    "usr/bin/mega-exec":{"bytes":204608,
                        "sha256":"f94819f2341c29d25c311c01f253552b94088612a5d4d3c53263b098e7cf36bb"},
}
MARKER="MAPID_W08B_DEBIAN13_OFFICIAL_PUBLIC_PAIR_OK"


def check_carrier(report):
    if report.get("vendor_package")!=PACKAGE or report.get("official_vendor_elf")!=ELFS:
        raise PhaseError("debian_carrier_differs_from_loader_receipt")


def private_vendor(work):
    report={"phase":"container_init","owned_server_reaped":False,"downloads":[]}
    try:
        if work!=Path("/work") or os.geteuid()==0 or set(sys.argv[1:])!={"--inside"}:
            raise PhaseError("wrong_debian_container_scope")
        with tempfile.TemporaryDirectory(prefix="g-", dir=work) as tmp:
            temp=Path(tmp)
            home, sock=acq.isolated_env(temp)
            binaries={}
            for member,facts in ELFS.items():
                name=Path(member).name
                role="server" if name.endswith("-server") else "client"
                folder=temp/role
                folder.mkdir(mode=0o700)
                p=Path("/official-mega")/name
                binary=p.read_bytes()
                hash_match(binary,facts["sha256"],facts["bytes"])
                target=folder/name
                with target.open("xb") as stream:
                    stream.write(binary)
                target.chmod(0o500)
                binaries[role]=target
            report["phase"]="start_pinned_vendor"
            process=subprocess.Popen([str(binaries["server"])],env=home,cwd=home["HOME"],
                                     start_new_session=True, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,preexec_fn=acq.limit_server)
            try:
                deadline=time.monotonic()+12
                while not acq.own_server(process,binaries["server"],sock):
                    if time.monotonic()>deadline:
                        raise PhaseError("debian_vendor_owned_server_not_ready")
                    time.sleep(.08)
                report["phase"]="verify_owned_vendor"
                result=acq.client(binaries["client"],home,("version",),8)
                if result.returncode or not re.search(
                        rb"(?im)^MEGAcmd version: 2\.7\.1\.[0-9]+: code [0-9]+[ \t]*$",result.stdout):
                    raise PhaseError(f"debian_vendor_version_exit_{result.returncode}")
                for label,(url,size) in acq.SOURCES.items():
                    report["phase"]="public_transfer_"+label
                    handle=PAIR[label][2]
                    if url.split("#")[0]!="https://mega.nz/file/"+handle or not acq.own_server(
                            process,binaries["server"],sock):
                        raise PhaseError("publisher_or_owned_peer_changed")
                    dest=temp/label
                    dest.mkdir(mode=0o700)
                    result=acq.client(binaries["client"],home,("get",url,str(dest)),95)
                    if result.returncode:
                        raise PhaseError(f"debian_anonymous_transfer_exit_{result.returncode}")
                    report["phase"]="public_payload_"+label
                    p=acq.payload_file(dest,size,PAIR[label][3])
                    target=work/(label+".apk")
                    if target.exists() or target.is_symlink():
                        raise PhaseError("approved_output_name_already_exists")
                    p.rename(target)
                    report["downloads"].append(label)
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=4)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=4)
                report["owned_server_reaped"]=process.poll() is not None
        report["phase"]="public_transfer_complete"
    except (PhaseError,OSError,subprocess.SubprocessError) as err:
        report["failure_class"]=str(err) if isinstance(err,PhaseError) else type(err).__name__
    return report


def container_copy(work,bins,output,depends,report):
    report["phase"]="pinned_debian_rootfs"
    data=debian.source_bytes(debian.DEBIAN_SOURCE,debian.DEBIAN_BYTES)
    hash_match(data,debian.DEBIAN_SHA,debian.DEBIAN_BYTES)
    rootfs=work/"rootfs.tar.gz"
    rootfs.write_bytes(data)
    base=prepared=cid=transport_cid=None
    report["debian_pinned_amd64_rootfs_sha256"]=debian.DEBIAN_SHA
    scripts=work/"verified_project_harness"
    scripts.mkdir(mode=0o755)
    own=Path(__file__).resolve(strict=True).parent
    for name in ("android_debian_public_pair.py","android_debian_loader_preflight.py",
                 "android_apk_preflight.py","android_linux_apk_acquire.py","android_linux_vendor_preflight.py"):
        shutil.copyfile(own/name,scripts/name)
        (scripts/name).chmod(0o444)
    call=debian.run_command
    try:
        base=debian.command_id(call(["docker","import","--platform","linux/amd64",str(rootfs)],
                                    "debian_image_import",55))
        rootfs.unlink()
        report["phase"]="signed_debian_dependencies_in_container"
        init="""
set -eu
test "$(dpkg --print-architecture)" = amd64
. /etc/os-release
test "$VERSION_CODENAME" = trixie
apt-get -o Acquire::Retries=0 -o APT::Update::Error-Mode=any update
apt-get -y --no-install-recommends install ca-certificates python3 libavcodec61 libavformat61 libavutil59 libfuse2t64 libswscale8
if [ -n "$1" ]; then apt-get -y --no-install-recommends satisfy "$1"; fi
apt-get clean
"""
        cid=debian.command_id(call(["docker","create","--security-opt","no-new-privileges",base,
                                    "/bin/sh","-c",init,"mapid-debian-init",depends],
                                   "dependency_container_create",20))
        call(["docker","start","-a",cid],"signed_distribution_dependency_install",150)
        prepared=debian.command_id(call(["docker","commit",cid],"dependency_container_snapshot",45))
        report["phase"]="exact_debian_portable_app_preflight"
        unrooted=["docker","run","--rm","--read-only","--cap-drop","ALL",
                  "--security-opt","no-new-privileges","--user",f"{os.getuid()}:{os.getgid()}"]
        vendor_mount=["--mount",f"type=bind,src={bins},dst=/official-mega,readonly"]
        for member in ELFS:
            executable="/official-mega/"+Path(member).name
            out=call([*unrooted,"--network","none",*vendor_mount,prepared,
                      "/lib64/ld-linux-x86-64.so.2","--list",executable],"offline_exact_elf_loader",20)
            if b" => /" not in out or b" => not found" in out:
                raise PhaseError("offline_exact_elf_loader_unresolved")
        report["phase"]="debian_public_transfer"
        transport_flags=["docker","create",*unrooted[3:]]
        transport_cid=debian.command_id(call([*transport_flags,"--network","bridge",*vendor_mount,
                     "--pids-limit","96","--memory","1g",
                     "--mount",f"type=bind,src={scripts},dst=/qa,readonly",
                     "--mount",f"type=bind,src={output},dst=/work",prepared,
                     "/usr/bin/python3","-I","-B","-c",
                     "import sys,runpy;sys.path.insert(0,'/qa');sys.argv=['/qa/android_debian_public_pair.py','--inside'];"
                     "runpy.run_path(sys.argv[0],run_name='__main__')"],
                    "owned_vendor_container_create",25))
        result=call(["docker","start","-a",transport_cid],"owned_vendor_container",230)
        if len(result)>2048:
            raise PhaseError("debian_transport_record_size")
        receipt=json.loads(result)
        status=receipt.get("phase","")
        reason=receipt.get("failure_class","")
        if (not re.fullmatch(r"[A-Za-z0-9_]{1,64}",status) or
                (reason and not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",reason))):
            raise PhaseError("debian_transport_record_format")
        report["phase"]="debian_"+status
        report["owned_vendor_server_reaped"]=receipt.get("owned_server_reaped") is True
        if (reason or receipt.get("downloads")!=list(acq.SOURCES) or status!="public_transfer_complete"
                or not report["owned_vendor_server_reaped"]):
            raise PhaseError(reason or "debian_transport_incomplete")
    finally:
        for cmd in (["docker","rm","-f",transport_cid] if transport_cid else [],
                    ["docker","rm","-f",cid] if cid else [],
                    ["docker","image","rm",prepared] if prepared else [],
                    ["docker","image","rm",base] if base else []):
            if cmd:
                subprocess.run(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=12,check=False)


def run():
    if (os.getenv("GITHUB_ACTIONS")!="true" or os.getenv("RUNNER_OS")!="Linux"
            or os.getenv("GITHUB_REPOSITORY")!=REPO or os.getenv("GITHUB_REF")!=BRANCH
            or sys.platform!="linux" or os.uname().machine!="x86_64" or os.geteuid()==0):
        raise PhaseError("disposable_hosted_x86_64_branch_required")
    base=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    report={"revision":os.environ["GITHUB_SHA"],"marker":None,"phase":"initial",
            "debian_provenance_run":PROVENANCE_RUN,"debian_provenance_sha":PROVENANCE_SHA,
            "host_system_dependencies_changed":False,"external_accounts_used":False,
            "apk_download_artifact":False,"apk_installed":False,"guest_booted":False,"game_started":False}
    try:
        with tempfile.TemporaryDirectory(prefix="mapid-w08-deb-pair-",dir=base) as tmp:
            work=Path(tmp)
            report["phase"]="pinned_apksigner"
            sdk=Path(os.environ.get("ANDROID_SDK_ROOT") or os.environ["ANDROID_HOME"]).resolve(strict=True)
            jar=sdk/"build-tools/36.0.0/lib/apksigner.jar"
            if not jar.is_file() or file_hash(jar)!=BUILD_TOOLS_FILES["lib/apksigner.jar"]:
                raise PhaseError("required_official_apksigner_not_available")
            deb=debian.official_deb(work,report)
            report["phase"]="exact_debian_vendor_package"
            if report.get("vendor_package")!=PACKAGE:
                raise PhaseError("debian_vendor_package_pin_mismatch")
            deps=debian.depends_metadata(deb)
            bins=debian.extract_members(deb,work,report)
            check_carrier(report)
            deb.unlink()
            output=work/"output"
            output.mkdir(mode=0o700)
            container_copy(work,bins,output,deps,report)
            report["phase"]="same_runner_public_pair_apk_verification"
            facts={}
            for label,(_,size) in acq.SOURCES.items():
                name,ver,handle,expected=PAIR[label]
                p=output/(label+".apk")
                meta=p.lstat()
                if not stat.S_ISREG(meta.st_mode) or meta.st_nlink!=1 or meta.st_size!=size or file_hash(p)!=expected:
                    raise PhaseError("exact_public_pair_hash_or_type_mismatch")
                facts[label]={"file_sha256":expected,"bytes":size,"package":name,"version":ver,
                              "official_handle":handle,**acq.verified_release(jar,p,label)}
            report["pair"]=facts
        report.update({"phase":"complete","marker":MARKER})
        print(MARKER)
    except (PhaseError,OSError,ValueError,KeyError,subprocess.SubprocessError,tarfile.TarError) as err:
        reason=str(err) if isinstance(err,PhaseError) else type(err).__name__
        report["failure_class"]=reason
        print("Debian APK acquisition stopped: "+report["phase"]+" / "+reason)
    finally:
        with (base/"mapid-w08b-debian-public-pair.json").open("x",encoding="utf-8") as stream:
            json.dump(report,stream,indent=2)
            stream.write("\n")
    return int(report["marker"]!=MARKER)


if __name__=="__main__":
    if sys.argv[1:]==["--inside"]:
        print(json.dumps(private_vendor(Path("/work"))))
    else:
        raise SystemExit(run())
