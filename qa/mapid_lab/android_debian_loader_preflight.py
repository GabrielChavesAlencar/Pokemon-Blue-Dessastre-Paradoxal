"""Authenticate the Debian_13 vendor build and inspect loader resolution offline."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request

import android_linux_vendor_preflight as probe
from android_linux_vendor_preflight import PhaseError


REPO="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH="refs/heads/feature/mapid-blocos-regionais"
MEGA_ORIGIN="https://mega.nz/linux/repo/Debian_13/"
MEGA_SIGNER="B01C811880480C854C73EC7E1A664B787094A482"
DEBIAN_SOURCE=("https://raw.githubusercontent.com/debuerreotype/docker-debian-artifacts/"
               "865e49bb5782df1fa4b4c4d8d474e3583b67bfda/trixie/oci/blobs/rootfs.tar.gz")
DEBIAN_SHA="133e21d3e00f3d2179ee10bc16a86f143abd8d09d42089b8b8542a3f01c80448"
DEBIAN_BYTES=49409288
DEBIAN_AMD64_MANIFEST="1c2fd3096624441883bc13fd646c376664b3ee8a990fde0f6246e567349512e9"
UID_GROUP="65534:65534"
LIBS=("libavcodec61","libavformat61","libavutil59","libfuse2t64","libswscale8")
MARKER="MAPID_W08B_DEBIAN13_OFFICIAL_PORTABLE_LOADER_OK"


def source_bytes(url, maximum):
    try:
        with urllib.request.build_opener(probe.NoRedirect).open(url,timeout=20) as response:
            if response.status!=200 or response.url!=url:
                raise PhaseError("unexpected_source_response")
            data=response.read(maximum+1)
    except urllib.error.HTTPError as err:
        raise PhaseError(f"http_{err.code}") from None
    except OSError:
        raise PhaseError("network_or_timeout") from None
    if not 0<len(data)<=maximum:
        raise PhaseError("remote_size_bound")
    return data


def run_command(args, label, seconds):
    result=subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,timeout=seconds)
    if result.returncode:
        raise PhaseError(f"{label}_exit_{result.returncode}")
    return result.stdout


def command_id(result):
    value=result.decode("ascii").strip()
    if not re.fullmatch(r"(?:sha256:)?[a-f0-9]{64}",value):
        raise PhaseError("docker_receipt_not_single_id")
    return value


def extract_members(deb, work, report):
    output=work/"bins"
    output.mkdir(mode=0o755)
    found={}
    proc=subprocess.Popen(["dpkg-deb","--fsys-tarfile",str(deb)],stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    try:
        with tarfile.open(fileobj=proc.stdout,mode="r|") as archive:
            for item in archive:
                name=item.name.removeprefix("./")
                if name not in probe.ELF_PATHS:
                    continue
                if name in found or not item.isfile() or not item.mode & 0o100 or not 0<item.size<=60_000_000:
                    raise PhaseError("vendor_binary_archive_mismatch")
                buf=archive.extractfile(item).read()
                if buf[:6]!=b"\x7fELF\x02\x01" or buf[18:20]!=b"\x3e\x00":
                    raise PhaseError("vendor_binary_not_amd64_elf")
                out=output/Path(name).name
                with out.open("xb") as stream:
                    stream.write(buf)
                out.chmod(0o555)
                found[name]={"sha256":probe.sha(buf),"bytes":len(buf)}
        if proc.wait(timeout=10)!=0 or set(found)!=set(probe.ELF_PATHS):
            raise PhaseError("vendor_portable_pair_incomplete")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=3)
        proc.stdout.close()
    report["official_vendor_elf"]=found
    return output


def official_deb(work,report):
    for name,limit in (("Release.key",65536),("Release",524288),("Release.gpg",65536)):
        report["phase"]="debian_vendor_"+name
        (work/name).write_bytes(source_bytes(MEGA_ORIGIN+name,limit))
    report["phase"]="pinned_debian_vendor_signer"
    home=work/"gpg"
    home.mkdir(mode=0o700)
    key=home/"vendor.gpg"
    run_command(["gpg","--batch","--no-options","--homedir",str(home),"--yes","--dearmor",
                 "--output",str(key),str(work/"Release.key")],"key_decode",10)
    sig=run_command(["gpgv","--homedir",str(home),"--status-fd","1","--keyring",str(key),
                     str(work/"Release.gpg"),str(work/"Release")],"vendor_release_signature",10)
    fingerprints=re.findall(rb"(?m)^\[GNUPG:\] VALIDSIG ([0-9A-F]{40,64}) ",sig)
    if fingerprints != [MEGA_SIGNER.encode("ascii")] or re.search(
            rb"(?m)^\[GNUPG:\] (?:BADSIG|ERRSIG|EXPSIG|EXPKEYSIG|REVKEYSIG) ",sig):
        raise PhaseError("vendor_release_signer_changed")
    report["vendor_release_verified_signer"]=MEGA_SIGNER
    report["phase"]="debian_signed_vendor_index"
    index,(digest,limit)=probe.release_index((work/"Release").read_bytes())
    if not 0<limit<=2_000_000:
        raise PhaseError("index_size_bound")
    body=source_bytes(MEGA_ORIGIN+index,limit)
    probe.hash_match(body,digest,limit)
    report["vendor_signed_index_sha256"]=digest
    path,version,digest,limit=probe.exact_package(probe.read_index(index,body))
    report["phase"]="debian_signed_vendor_deb"
    if not 0<limit<=70_000_000:
        raise PhaseError("vendor_deb_size_bound")
    body=source_bytes(MEGA_ORIGIN+path,limit)
    probe.hash_match(body,digest,limit)
    deb=work/"vendor.deb"
    deb.write_bytes(body)
    report["vendor_package"]={"version":version,"bytes":limit,"sha256":digest}
    return deb


def depends_metadata(deb):
    deps=run_command(["dpkg-deb","-f",str(deb),"Depends"],"vendor_control_fields",10).decode("ascii").strip()
    # Only trust Debian relationship syntax without apt header, paths or flags.
    if deps and (len(deps)>4000 or not re.fullmatch(r"[a-z0-9][A-Za-z0-9+=<>().,:| ~-]*",deps)):
        raise PhaseError("vendor_declared_dependencies_format")
    return deps


def container_preflight(work,binaries,deps,report):
    report["phase"]="pinned_debian_rootfs"
    data=source_bytes(DEBIAN_SOURCE,DEBIAN_BYTES)
    probe.hash_match(data,DEBIAN_SHA,DEBIAN_BYTES)
    rootfs=work/"rootfs.tar.gz"
    rootfs.write_bytes(data)
    report["debian_pinned_amd64_rootfs_sha256"]=DEBIAN_SHA
    report["debian_published_oci_manifest_sha256"]=DEBIAN_AMD64_MANIFEST
    base=None
    prepared=None
    cid=None
    try:
        base=command_id(run_command(["docker","import","--platform","linux/amd64",str(rootfs)],
                                    "debian_image_import",55))
        rootfs.unlink()
        report["phase"]="signed_debian_dependencies_in_container"
        init="""
set -eu
test "$(dpkg --print-architecture)" = amd64
. /etc/os-release
test "$VERSION_CODENAME" = trixie
apt-get -o Acquire::Retries=0 -o APT::Update::Error-Mode=any update
apt-get -y --no-install-recommends install libavcodec61 libavformat61 libavutil59 libfuse2t64 libswscale8
if [ -n "$1" ]; then apt-get -y --no-install-recommends satisfy "$1"; fi
apt-get clean
"""
        cid=command_id(run_command(["docker","create","--security-opt","no-new-privileges",base,
                                    "/bin/sh","-c",init,"mapid-debian-init",deps],
                                   "dependency_container_create",20))
        run_command(["docker","start","-a",cid],"signed_distribution_dependency_install",120)
        prepared=command_id(run_command(["docker","commit",cid],"dependency_container_snapshot",40))
        report["phase"]="networkless_dynamic_loader_resolution"
        for path in probe.ELF_PATHS:
            name=Path(path).name
            result=run_command(["docker","run","--rm","--network","none","--read-only",
                                "--cap-drop","ALL","--security-opt","no-new-privileges",
                                "--user",UID_GROUP,"--mount",f"type=bind,src={binaries},dst=/probe,readonly",
                                prepared,"/lib64/ld-linux-x86-64.so.2","--list","/probe/"+name],
                               "offline_loader_"+name,20).decode("ascii",errors="replace")
            missing=re.findall(r"(?m)^\s*(lib[A-Za-z0-9_.+-]{1,75}\.so(?:\.[0-9]+)*) => not found\s*$",result)
            if missing or " => /" not in result:
                report["missing_libs"]=sorted(set(missing))
                raise PhaseError("offline_dependency_resolution_incomplete")
            report.setdefault("resolved_binaries",[]).append(name)
        versions=run_command(["docker","run","--rm","--network","none","--read-only","--cap-drop","ALL",
                              "--security-opt","no-new-privileges","--user",UID_GROUP,prepared,
                              "dpkg-query","-W","-f","${binary:Package} ${Version}\\n",*LIBS],
                             "package_receipt",20).decode("ascii").splitlines()
        if len(versions)!=len(LIBS) or any(
                not re.fullmatch(r"[a-z0-9-]+(?::amd64)? [0-9][A-Za-z0-9.+~:-]{0,70}",row)
                for row in versions):
            raise PhaseError("distribution_version_receipt_invalid")
        report["signed_debian_library_versions"]=versions
    finally:
        for cmd in (["docker","rm","-f",cid] if cid else [],
                    ["docker","image","rm",prepared] if prepared else [],
                    ["docker","image","rm",base] if base else []):
            if cmd:
                subprocess.run(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=12,
                               check=False)


def run():
    if (os.getenv("GITHUB_ACTIONS")!="true" or os.getenv("RUNNER_OS")!="Linux"
            or os.getenv("GITHUB_REPOSITORY")!=REPO or os.getenv("GITHUB_REF")!=BRANCH
            or sys.platform!="linux" or os.uname().machine!="x86_64" or os.geteuid()==0):
        raise PhaseError("disposable_hosted_x86_64_branch_required")
    base=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    report={"revision":os.environ["GITHUB_SHA"],"phase":"initial","marker":None,
            "host_system_dependencies_changed":False,"vendor_application_launched":False,
            "apk_downloaded":False,"apk_installed":False,"guest_booted":False}
    try:
        with tempfile.TemporaryDirectory(prefix="mapid-w08-debian-",dir=base) as tmp:
            work=Path(tmp)
            deb=official_deb(work,report)
            report["phase"]="authenticated_vendor_binary_members"
            deps=depends_metadata(deb)
            binary_root=extract_members(deb,work,report)
            deb.unlink()
            container_preflight(work,binary_root,deps,report)
        report.update({"phase":"complete","marker":MARKER})
        print(MARKER)
    except (PhaseError,KeyError,UnicodeError,OSError,tarfile.TarError,subprocess.SubprocessError) as err:
        category=str(err) if isinstance(err,PhaseError) else type(err).__name__
        report["failure_class"]=category
        print("Debian loader preflight stopped: "+report["phase"]+" / "+category)
    finally:
        with (base/"mapid-w08b-debian-loader.json").open("x",encoding="utf-8") as stream:
            json.dump(report,stream,indent=2)
            stream.write("\n")
    return int(report["marker"]!=MARKER)


if __name__=="__main__":
    raise SystemExit(run())
