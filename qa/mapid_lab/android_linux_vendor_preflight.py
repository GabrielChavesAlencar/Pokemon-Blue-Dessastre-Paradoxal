"""Observe and authenticate the official Linux MEGAcmd carrier, never execute it."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request


ORIGIN = "https://mega.nz/linux/repo/xUbuntu_24.04/"
MARKER = "MAPID_W08B_LINUX_VENDOR_PACKAGE_AUTHENTICATED"
ELF_PATHS = ("usr/bin/mega-exec", "usr/bin/mega-cmd-server")


class PhaseError(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, msg, headers, fp)


def grab(path, maximum):
    url = ORIGIN + path
    try:
        with urllib.request.build_opener(NoRedirect).open(url, timeout=12) as response:
            if response.status != 200 or response.url != url:
                raise PhaseError("unexpected_http")
            data = response.read(maximum + 1)
    except urllib.error.HTTPError as err:
        raise PhaseError("http_" + str(err.code)) from None
    except (OSError, urllib.error.URLError):
        raise PhaseError("network_or_timeout") from None
    if not data or len(data) > maximum:
        raise PhaseError("download_size_bound")
    return data


def capture(args, phase):
    result=subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=20, check=False)
    if result.returncode:
        raise PhaseError(f"{phase}_exit_{result.returncode}")
    return result.stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def hash_match(data, digest, size):
    if len(data) != size or sha(data) != digest:
        raise PhaseError("signed_size_or_digest_mismatch")


def release_index(data):
    rows={}
    in_hashes=False
    for line in data.decode("utf-8").splitlines():
        if line == "SHA256:":
            in_hashes=True
            continue
        if not line.startswith((" ", "\t")):
            in_hashes=False
        if in_hashes:
            row=re.fullmatch(r"\s+([0-9a-f]{64})\s+([0-9]{1,12})\s+(\S+)",line)
            if row:
                path=row[3].removeprefix("./")
                if path in rows:
                    raise PhaseError("ambiguous_signed_index")
                rows[path]=(row[1],int(row[2]))
    for path in ("Packages", "Packages.gz"):
        if path in rows:
            return path, rows[path]
    raise PhaseError("no_signed_packages_index")


def read_index(chosen, payload):
    if chosen.endswith(".gz"):
        with gzip.GzipFile(fileobj=io.BytesIO(payload)) as archive:
            payload=archive.read(2_000_001)
    if not 0 < len(payload) <= 2_000_000:
        raise PhaseError("unpacked_index_size_bound")
    return payload.decode("utf-8")


def exact_package(index):
    rows=[]
    for stanza in re.split(r"\n\s*\n",index):
        if "Package: megacmd" not in stanza.splitlines():
            continue
        fields={}
        for line in stanza.splitlines():
            key,sep,val=line.partition(": ")
            if sep and key in ("Package","Architecture","Version","Filename","SHA256","Size"):
                if key in fields:
                    raise PhaseError("ambiguous_package_field")
                fields[key]=val
        if fields.get("Package") != "megacmd" or fields.get("Architecture") != "amd64":
            continue
        filename=fields.get("Filename","").removeprefix("./")
        version=fields.get("Version","")
        digest=fields.get("SHA256","")
        size=fields.get("Size","")
        if not all((re.fullmatch(r"amd64/megacmd_[A-Za-z0-9+.~_-]{1,90}_amd64\.deb",filename),
                    re.fullmatch(r"[0-9][A-Za-z0-9:~.+-]{0,63}",version),
                    re.fullmatch(r"[a-f0-9]{64}",digest),re.fullmatch(r"[0-9]{1,9}",size))):
            raise PhaseError("malformed_signed_package_row")
        rows.append((filename,version,digest,int(size)))
    if len(rows)!=1:
        raise PhaseError("official_amd64_package_not_unique")
    return rows[0]


def archive_members(deb):
    rows={}
    run=subprocess.Popen(["dpkg-deb","--fsys-tarfile",str(deb)],
                         stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    try:
        with tarfile.open(fileobj=run.stdout,mode="r|") as archive:
            for item in archive:
                path=item.name.removeprefix("./").rstrip("/")
                if path not in ELF_PATHS:
                    continue
                if path in rows or not item.isfile() or not item.mode & 0o100 or not 0<item.size<=50_000_000:
                    raise PhaseError("portable_binary_member_invalid")
                binary=archive.extractfile(item).read()
                if binary[:5]!=b"\x7fELF\x02" or binary[5:6]!=b"\x01" or binary[18:20]!=b"\x3e\x00":
                    raise PhaseError("portable_binary_not_amd64_elf")
                rows[path]={"bytes":len(binary),"sha256":sha(binary)}
        if run.wait(timeout=10)!=0 or set(rows)!=set(ELF_PATHS):
            raise PhaseError("portable_binary_missing")
    finally:
        if run.poll() is None:
            run.kill()
            run.wait(timeout=5)
        run.stdout.close()
    return rows


def run():
    if (os.getenv("GITHUB_ACTIONS")!="true" or os.getenv("RUNNER_OS")!="Linux"
            or os.getenv("GITHUB_REPOSITORY")!="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
            or os.getenv("GITHUB_REF")!="refs/heads/feature/mapid-blocos-regionais"
            or sys.platform!="linux" or platform.machine()!="x86_64"):
        raise PhaseError("disposable_hosted_branch_required")
    base=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    report={"revision":os.environ["GITHUB_SHA"],"marker":None,"phase":"initial",
            "official_key_delivery":"HTTPS on the canonical MEGA host per vendor whitepaper",
            "portable_tool_executed":False,"system_package_installed":False,"apk_downloaded":False,
            "apk_installed":False,"guest_booted":False}
    try:
        with tempfile.TemporaryDirectory(prefix="mapid-w08b-linux-provenance-",dir=base) as tmp:
            work=Path(tmp)
            for name,maximum in (("Release.key",65_536),("Release",524_288),("Release.gpg",65_536)):
                report["phase"]=name
                (work/name).write_bytes(grab(name,maximum))
            report["phase"]="release_signature"
            home=work/"gnupg"
            home.mkdir(mode=0o700)
            keyring=home/"publisher.gpg"
            capture(["gpg","--batch","--no-options","--homedir",str(home),"--yes",
                     "--dearmor","--output",str(keyring),str(work/"Release.key")],"key_decode")
            verdict=capture(["gpgv","--homedir",str(home),"--status-fd","1","--keyring",str(keyring),
                             str(work/"Release.gpg"),str(work/"Release")],"release_verify")
            signers=re.findall(rb"(?m)^\[GNUPG:\] VALIDSIG ([0-9A-F]{40,64}) ",verdict)
            if len(signers)!=1 or any(b"[GNUPG:] "+error in verdict for error in
                                      (b"BADSIG",b"ERRSIG",b"EXPSIG",b"EXPKEYSIG",b"REVKEYSIG")):
                raise PhaseError("release_valid_signer_not_unique")
            report["release_verified_signer"]=signers[0].decode("ascii")
            report["phase"]="signed_package_index"
            path,(digest,size)=release_index((work/"Release").read_bytes())
            if not 0<size<=2_000_000:
                raise PhaseError("signed_index_size_bound")
            payload=grab(path,2_000_000)
            hash_match(payload,digest,size)
            report["index_sha256"]=digest
            path,version,digest,size=exact_package(read_index(path,payload))
            report["phase"]="signed_vendor_package"
            if not 0<size<=70_000_000:
                raise PhaseError("vendor_deb_size_bound")
            payload=grab(path,70_000_000)
            hash_match(payload,digest,size)
            deb=work/"vendor.deb"
            deb.write_bytes(payload)
            report.update({"version":version,"package_sha256":digest,"package_bytes":size})
            report["phase"]="portable_member_inventory"
            report["portable_members"]=archive_members(deb)
            report.update({"marker":MARKER,"phase":"complete"})
            print(MARKER)
    except (PhaseError, OSError, ValueError, subprocess.SubprocessError, tarfile.TarError) as err:
        reason=str(err) if isinstance(err,PhaseError) else type(err).__name__
        report["failure_class"]=reason
        print("Linux official carrier stopped: "+report["phase"]+" / "+reason)
    finally:
        with (base/"mapid-w08b-linux-vendor-provenance.json").open("x",encoding="utf-8") as out:
            json.dump(report,out,indent=2)
            out.write("\n")
    return int(report["marker"] != MARKER)


if __name__=="__main__":
    raise SystemExit(run())
