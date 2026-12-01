"""Fingerprint only: do not install or run official APKs, and do not redistribute."""
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import zipfile


PAIR = {
    "joiplay": ("cyou.joiplay.joiplay", "1.21.000", "br4nwQ4b",
                "9adcd60012a2369fabd48d16d115791159b605508fe459485fc9d9fa7d16012c"),
    "rpgmaker": ("cyou.joiplay.runtime.rpgmaker", "1.22.00", "W6YGSICD",
                 "40a1e4ba5e327278c596da29fa33e5cc3f9a53fa56b58fecb8242394827e4236"),
}
PAIR_SIGNER = "17ae227147e8ac4c3daab4a5b7baa63af16f9608b4ae5048cb018c7b4bbfd1f7"
ABIS = {"arm64-v8a", "armeabi-v7a", "x86", "x86_64", "riscv64"}


def version_metadata(text, expected_package, expected_version):
    row=re.search(r"(?m)^package: name='([a-z0-9.]+)' versionCode='([0-9]+)' versionName='([0-9.]+(?:-patreon)?)'",text)
    sdk=re.search(r"(?m)^sdkVersion:'([0-9]+)'",text)
    target=re.search(r"(?m)^targetSdkVersion:'([0-9]+)'",text)
    if not row or not sdk or row[1]!=expected_package or row[3].removesuffix("-patreon")!=expected_version:
        raise ValueError("Official APK package/version/min SDK metadata mismatch")
    return {"package":row[1],"version_code":int(row[2]),"version_name":row[3],
            "min_sdk":int(sdk[1]),"target_sdk":int(target[1]) if target else None}


def signature_metadata(raw):
    rows=re.findall(r"(?im)^Signer #([1-9][0-9]*) certificate SHA-256 digest: ([a-f0-9]{64})[ \t]*$",raw)
    schemes=sorted({int(n) for n in re.findall(
        r"(?im)^Verified using v([23]) scheme .*: true[ \t]*$",raw)})
    if len(rows)!=1 or rows[0][0]!="1" or not schemes:
        raise ValueError("APK does not have one independently parsed v2/v3 signature")
    return {"certificate_sha256":rows[0][1].lower(),"verified_signature_schemes":schemes}


def libs(path):
    facts = {}
    with zipfile.ZipFile(path) as z:
        rows=z.infolist()
        if not 0<len(rows)<=30_000 or len({r.filename for r in rows})!=len(rows):
            raise ValueError("APK member inventory unrecognized")
        for r in rows:
            p=PurePosixPath(r.filename)
            if p.is_absolute() or ".." in p.parts or chr(92) in r.filename:
                raise ValueError("APK path inventory is inconsistent")
            if len(p.parts)==3 and p.parts[0]=="lib" and p.name.endswith(".so"):
                abi=p.parts[1]
                if abi not in ABIS or not re.fullmatch(r"[A-Za-z0-9_+.-]{1,120}\.so",p.name):
                    raise ValueError("APK native library inventory is inconsistent")
                facts.setdefault(abi,[]).append(p.name)
        if "AndroidManifest.xml" not in z.namelist():
            raise ValueError("Not an Android APK")
    return {n:sorted(v) for n,v in sorted(facts.items())}


def sdk_tools(sdk):
    tools=[]
    for p in (sdk/"build-tools").iterdir():
        m=re.fullmatch(r"([0-9]+)\.([0-9]+)\.([0-9]+)",p.name)
        if m and (p/"aapt.exe").is_file() and (p/"lib/apksigner.jar").is_file():
            tools.append((tuple(map(int,m.groups())),p))
    if not tools:
        raise ValueError("No preinstalled Android build-tools with both two read-only verifiers")
    return max(tools)[1]


def command(args):
    outcome=subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace",timeout=30)
    if outcome.returncode!=0:
        raise ValueError("Trusted APK inspection command failed")
    return outcome.stdout


def file_hash(p):
    with p.open("rb") as stream:
        hash_ = sha256()
        for part in iter(lambda:stream.read(1_048_576),b""):
            hash_.update(part)
        return hash_.hexdigest()


def run():
    if os.name!="nt" or os.getenv("GITHUB_ACTIONS")!="true" or os.getenv("RUNNER_OS")!="Windows":
        raise ValueError("Disposable official-source hosted acquisition only")
    base=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    scratch=base/"mapid-w08b-acquisition"
    if scratch!=scratch.resolve(strict=True) or not scratch.is_dir():
        raise ValueError("Wrong acquisition root")
    transport=json.loads((scratch/"transport.json").read_text("utf-8"))
    if transport.get("installer_executed") is not False or any(
            not re.fullmatch("[0-9a-f]{64}",transport[label].get("binary_sha256",""))
            for label in ("installer","server","client")):
        raise ValueError("MEGA executable provenance missing")
    sdk=Path(os.environ.get("ANDROID_SDK_ROOT") or os.environ["ANDROID_HOME"]).resolve(strict=True)
    tools=sdk_tools(sdk)
    facts={}
    for label,(package,version,handle,pinned_sha) in PAIR.items():
        p=scratch/(label+".apk")
        if p!=p.resolve(strict=True) or not p.is_file():
            raise ValueError("Invalid temporary APK path")
        payload_hash=file_hash(p)
        if payload_hash != pinned_sha:
            raise ValueError("Official APK bytes differ from the approved fingerprint")
        sig=signature_metadata(command(["java","-jar",str(tools/"lib/apksigner.jar"),"verify","--verbose","--print-certs",str(p)]))
        if sig["certificate_sha256"] != PAIR_SIGNER:
            raise ValueError("Official APK signer does not match the independently verified fingerprint")
        badging=command([str(tools/"aapt.exe"),"dump","badging",str(p)])
        facts[label]={**version_metadata(badging,package,version),**sig,
                      "publisher_handle":handle,"file_sha256":payload_hash,"bytes":p.stat().st_size,
                      "native_libraries_by_abi":libs(p)}
    a,b=(facts[k] for k in PAIR)
    report={"marker":"MAPID_W08B_OFFICIAL_APK_METADATA_OK","revision":os.environ["GITHUB_SHA"],
            "hosted_runner":"windows-2022","build_tools_version":tools.name,"vendor_transport":transport,
            "pair":facts,"pair_has_same_observed_signer":a["certificate_sha256"]==b["certificate_sha256"],
            "abi_intersection":sorted(set(a["native_libraries_by_abi"]) & set(b["native_libraries_by_abi"])),
             "trust_anchor":"Official public publisher catalogue, matched pinned exact APK files, and independently verified pinned signer.",
            "independently_verified_signer":PAIR_SIGNER,
            "apk_installed":False,"game_started":False,"external_accounts_used":False,
            "native_compatibility_proven":False}
    with (base/"mapid-w08b-acquisition.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2)
        f.write("\n")
    print(report["marker"])


if __name__=="__main__":
    run()
