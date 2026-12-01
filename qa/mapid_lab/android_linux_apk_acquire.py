"""Acquire and verify only the approved public APKs on one disposable Linux runner."""
import json
import os
from pathlib import Path
import platform
import re
import resource
import socket
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile
import time

from android_apk_preflight import BUILD_TOOLS_FILES, PAIR, file_hash, signature_metadata
from android_linux_vendor_preflight import PhaseError, grab, hash_match


REPO="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH="refs/heads/feature/mapid-blocos-regionais"
PROVENANCE_HEAD="b127e308c9476cf84d0c5ff21119136de8a1302d"
PROVENANCE_RUN=46771044557
PROVENANCE_SIGNER="B01C811880480C854C73EC7E1A664B787094A482"
PACKAGE="amd64/megacmd_2.7.1-1.1_amd64.deb"
PACKAGE_SHA="4a32e1eaff25157fb94f834ab883430a1592f81a1a6d71b94576507848e313e7"
PACKAGE_SIZE=21372756
BINARIES={
    "usr/bin/mega-cmd-server":(45777896,"040cff51b74b60071f1c86571517394d20c66f57a5b5f5e1d047e35b0e6096c7","server"),
    "usr/bin/mega-exec":(285192,"6a2c5a88bcd98dad9c7c0ec00e9192a31b509ca05bf47921218dbbf0486d5be1","client"),
}
# Exact public links from JoiPlay's official catalogue/release, already validated
# on Windows and matched to the independently verified approved files.
SOURCES={
    "joiplay":("https://mega.nz/file/br4nwQ4b#rAPGU8CikRV9_aSeO88lmIzfpKRPcSWBdZP-Dka_xCQ",27719139),
    "rpgmaker":("https://mega.nz/file/W6YGSICD#6STWXjcEBdg31MNdvAstIz_4PjFAbKPR1R8DNGSbOlk",83917753),
}
MARKER="MAPID_W08B_LINUX_OFFICIAL_APK_ACQUISITION_OK"


def read_binary_members(deb, root):
    found={}
    proc=subprocess.Popen(["dpkg-deb","--fsys-tarfile",str(deb)],stdout=subprocess.PIPE,
                          stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        with tarfile.open(fileobj=proc.stdout,mode="r|") as archive:
            for item in archive:
                member=item.name.removeprefix("./")
                if member not in BINARIES:
                    continue
                size,digest,role=BINARIES[member]
                if role in found or not item.isfile() or not item.mode & 0o100 or item.size!=size:
                    raise PhaseError("portable_member_mismatch")
                binary=archive.extractfile(item).read()
                hash_match(binary,digest,size)
                d=root/role
                d.mkdir(mode=0o700)
                target=d/Path(member).name
                with target.open("xb") as stream:
                    stream.write(binary)
                target.chmod(0o500)
                found[role]=target
        if proc.wait(timeout=10) or set(found)!={"client","server"}:
            raise PhaseError("portable_members_incomplete")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
        proc.stdout.close()
    return found


def isolated_env(work):
    home=work/"h"
    home.mkdir(mode=0o700)
    conf=home/".megaCmd"
    conf.mkdir(mode=0o700)
    sock=conf/"m.sock"
    if len(os.fsencode(sock))>=100:
        raise PhaseError("owned_socket_path_too_long")
    disabled=work/"no-programs"
    disabled.mkdir(mode=0o700)
    # Absolute owned client path; empty PATH and split executable directories
    # prevent its fallback auto-start from finding a second server.
    return {"HOME":str(home),"TMPDIR":str(work),"PATH":str(disabled),
            "LC_ALL":"C.UTF-8","MEGACMD_SOCKET_NAME":sock.name},sock


def own_server(server, executable, sock):
    if server.poll() is not None:
        raise PhaseError(f"portable_server_exit_{server.returncode}")
    if Path(f"/proc/{server.pid}/exe").resolve(strict=True)!=executable:
        return False
    try:
        meta=sock.lstat()
    except FileNotFoundError:
        return False
    if not stat.S_ISSOCK(meta.st_mode) or meta.st_uid!=os.geteuid():
        raise PhaseError("socket_not_runner_owned")
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as connection:
        connection.settimeout(1.0)
        try:
            connection.connect(str(sock))
        except ConnectionRefusedError:
            return False
        pid,uid,_=struct.unpack("3i",connection.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,
                                                         struct.calcsize("3i")))
    if (pid,uid)!=(server.pid,os.geteuid()):
        raise PhaseError("socket_peer_not_exact_child")
    return True


def limit_server():
    cap=105_000_000
    resource.setrlimit(resource.RLIMIT_FSIZE,(cap,cap))


def client(binary, env, args, timeout):
    return subprocess.run([str(binary),*args],env=env,cwd=env["HOME"],timeout=timeout,
                          stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)


def payload_file(directory, expected, digest):
    files=list(directory.iterdir())
    if len(files)!=1:
        raise PhaseError("transfer_file_not_unique")
    p=files[0]
    meta=p.lstat()
    if p.suffix!=".apk" or not stat.S_ISREG(meta.st_mode) or meta.st_nlink!=1 or meta.st_size!=expected:
        raise PhaseError("transfer_file_type_or_size_mismatch")
    if file_hash(p)!=digest:
        raise PhaseError("approved_apk_hash_mismatch")
    return p


def verified_release(jar, apk, label):
    # The official build-tools 36 Linux and Windows jars are byte-identical.
    verdict=subprocess.run(["java","-jar",str(jar),"verify","--verbose","--print-certs",str(apk)],
                           capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=30)
    if verdict.returncode:
        raise PhaseError(f"official_apksigner_exit_{verdict.returncode}")
    return signature_metadata(verdict.stdout,label,"36.0.0")


def acquire(work, report):
    report["phase"]="official_pinned_vendor_package"
    deb=work/"vendor.deb"
    package=grab(PACKAGE,PACKAGE_SIZE)
    hash_match(package,PACKAGE_SHA,PACKAGE_SIZE)
    deb.write_bytes(package)
    report["phase"]="pinned_vendor_elf_members"
    bins=read_binary_members(deb,work)
    deb.unlink()
    report["phase"]="pinned_vendor_loader_check"
    for binary in bins.values():
        deps=subprocess.run(["/usr/bin/ldd",str(binary)],capture_output=True,text=True,timeout=12)
        if deps.returncode:
            raise PhaseError(f"pinned_vendor_loader_exit_{deps.returncode}")
        missing=re.findall(r"(?m)^\s*(lib[A-Za-z0-9_.+-]{1,75}\.so(?:\.[0-9]+)*) => not found\s*$",deps.stdout)
        if missing:
            report["missing_library_dependencies"]=sorted(set(missing))
            raise PhaseError("pinned_vendor_runtime_library_missing")
    report["phase"]="pinned_apksigner"
    sdk=Path(os.environ.get("ANDROID_SDK_ROOT") or os.environ["ANDROID_HOME"]).resolve(strict=True)
    jar=sdk/"build-tools/36.0.0/lib/apksigner.jar"
    if not jar.is_file() or file_hash(jar)!=BUILD_TOOLS_FILES["lib/apksigner.jar"]:
        raise PhaseError("required_official_apksigner_not_available")
    report["phase"]="isolated_server"
    env,sock=isolated_env(work)
    server=subprocess.Popen([str(bins["server"])],env=env,cwd=env["HOME"],start_new_session=True,
                            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                            preexec_fn=limit_server)
    try:
        cutoff=time.monotonic()+12
        while not own_server(server,bins["server"],sock):
            if time.monotonic()>=cutoff:
                raise PhaseError("exact_owned_server_not_ready")
            time.sleep(.08)
        version=client(bins["client"],env,("version",),8)
        if version.returncode or not re.search(
                rb"(?im)^MEGAcmd version: 2\.7\.1\.[0-9]+: code [0-9]+[ \t]*$",version.stdout):
            raise PhaseError(f"portable_version_check_exit_{version.returncode}")
        report["owned_transport_peer_verified"]=True
        report["pair"]={}
        for label,(link,size) in SOURCES.items():
            name,ver,handle,digest=PAIR[label]
            report["phase"]="anonymous_public_"+label
            if link.split("#")[0]!="https://mega.nz/file/"+handle or not own_server(server,bins["server"],sock):
                raise PhaseError("publisher_handle_or_owned_peer_mismatch")
            destination=work/label
            destination.mkdir(mode=0o700)
            result=client(bins["client"],env,("get",link,str(destination)),95)
            if result.returncode:
                raise PhaseError(f"anonymous_transfer_exit_{result.returncode}")
            report["phase"]="exact_apk_file_"+label
            package_file=payload_file(destination,size,digest)
            report["phase"]="pinned_apk_signature_"+label
            facts=verified_release(jar,package_file,label)
            report["pair"][label]={"bytes":size,"file_sha256":digest,
                                    "pinned_package":name,"pinned_version":ver,**facts}
    finally:
        if server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=3)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=3)
        report["owned_server_reaped"]=server.poll() is not None


def run():
    if (os.getenv("GITHUB_ACTIONS")!="true" or os.getenv("RUNNER_OS")!="Linux"
            or os.getenv("GITHUB_REPOSITORY")!=REPO or os.getenv("GITHUB_REF")!=BRANCH
            or sys.platform!="linux" or platform.machine()!="x86_64" or os.geteuid()==0):
        raise PhaseError("disposable_hosted_unprivileged_branch_required")
    base=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    report={"revision":os.environ["GITHUB_SHA"],"marker":None,"phase":"initial",
            "carrier_signed_provenance_run":PROVENANCE_RUN,"carrier_signed_provenance_head":PROVENANCE_HEAD,
            "carrier_signer":PROVENANCE_SIGNER,"carrier_sha256":PACKAGE_SHA,
            "external_account_used":False,"apk_installed":False,"guest_booted":False,
            "apk_artifact_written":False,"game_started":False}
    try:
        with tempfile.TemporaryDirectory(prefix="m8-",dir=base) as tmp:
            acquire(Path(tmp),report)
        report.update({"marker":MARKER,"phase":"complete"})
        print(MARKER)
    except (PhaseError,OSError,ValueError,KeyError,subprocess.SubprocessError,tarfile.TarError) as err:
        reason=str(err) if isinstance(err,PhaseError) else type(err).__name__
        report["failure_class"]=reason
        print("Linux public APK acquisition stopped: "+report["phase"]+" / "+reason)
    finally:
        with (base/"mapid-w08b-linux-pair.json").open("x",encoding="utf-8") as out:
            json.dump(report,out,indent=2)
            out.write("\n")
    return int(report["marker"]!=MARKER)


if __name__=="__main__":
    raise SystemExit(run())
