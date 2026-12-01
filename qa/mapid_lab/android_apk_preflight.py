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
BUILD_TOOLS_FILES = {
    "lib/apksigner.jar": "3716d9311e55d2b0918a2fd9d54ba9e406c5f6abeea700b287f11259bc163dec",
    "aapt.exe": "c528418af0c5152650d9532485f371e8eed98e1436d1ab1a197580b97917b561",
}


def version_metadata(text, expected_package, expected_version):
    row=re.search(r"(?m)^package: name='([a-z0-9.]+)' versionCode='([0-9]+)' versionName='([0-9.]+(?:-patreon)?)'",text)
    sdk=re.search(r"(?m)^sdkVersion:'([0-9]+)'",text)
    target=re.search(r"(?m)^targetSdkVersion:'([0-9]+)'",text)
    if not row or not sdk or row[1]!=expected_package or row[3].removesuffix("-patreon")!=expected_version:
        raise ValueError("Official APK package/version/min SDK metadata mismatch")
    return {"package":row[1],"version_code":int(row[2]),"version_name":row[3],
            "min_sdk":int(sdk[1]),"target_sdk":int(target[1]) if target else None}


def signature_metadata(raw, label, tools_version):
    # The exact Build Tools 36.0.0 verifier was independently exercised on
    # both pinned files. Parse only its documented success grammar.
    lines=raw.splitlines()
    rows=[]
    counts=[]
    schemes={
        "1":"JAR signing", "2":"APK Signature Scheme v2", "3":"APK Signature Scheme v3",
        "3.1":"APK Signature Scheme v3.1", "4":"APK Signature Scheme v4",
    }
    statuses={}
    for line in lines:
        signer=re.fullmatch(r"Signer #([1-9][0-9]*) certificate SHA-256 digest: ([a-fA-F0-9]{64})",line)
        count=re.fullmatch(r"Number of signers: ([0-9]{1,3})",line)
        if signer:
            rows.append(signer.groups())
        if count:
            counts.append(count[1])
        for version,description in schemes.items():
            prefix=f"Verified using v{version} scheme ({description}): "
            if line==prefix+"true" or line==prefix+"false":
                statuses.setdefault(version,[]).append(line[len(prefix):])
    expected={"1":["true"],"2":["true"],"3":["false"],"3.1":["false"],"4":["false"]}
    print(f"APK signature: {label} build_tools={tools_version} verifies_line={lines.count('Verifies')} "
          f"signer_count_fields={len(counts)} digest_fields={len(rows)} "
          + " ".join(f"v{v}=" + (statuses[v][0] if len(statuses.get(v,[]))==1
                                  else "multiple" if v in statuses else "missing") for v in expected))
    if lines.count("Verifies")!=1 or counts!=["1"] or len(rows)!=1 or rows[0][0]!="1" or statuses!=expected:
        raise ValueError("APK signature does not match the independently verified one-signer v1/v2 profile")
    digest=rows[0][1].lower()
    if digest!=PAIR_SIGNER:
        raise ValueError("Official APK signer does not match the independently verified fingerprint")
    return {"certificate_sha256":digest,"verified_signature_schemes":[1,2]}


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
    # Keep the known CLI format that independently verified the exact pair.
    tools=sdk/"build-tools"/"36.0.0"
    for rel,expected in BUILD_TOOLS_FILES.items():
        verifier=tools/rel
        if not verifier.is_file():
            raise ValueError("Preinstalled Android Build Tools 36.0.0 read-only verifiers are unavailable")
        if file_hash(verifier)!=expected:
            raise ValueError("Android Build Tools 36.0.0 verifier differs from the official package fingerprint")
    return tools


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
        sig=signature_metadata(command(
            ["java","-jar",str(tools/"lib/apksigner.jar"),"verify","--verbose","--print-certs",str(p)]),
            label,tools.name)
        badging=command([str(tools/"aapt.exe"),"dump","badging",str(p)])
        facts[label]={**version_metadata(badging,package,version),**sig,
                      "publisher_handle":handle,"file_sha256":payload_hash,"bytes":p.stat().st_size,
                      "native_libraries_by_abi":libs(p)}
    a,b=(facts[k] for k in PAIR)
    report={"marker":"MAPID_W08B_OFFICIAL_APK_METADATA_OK","revision":os.environ["GITHUB_SHA"],
            "hosted_runner":"windows-2022","build_tools_version":tools.name,"vendor_transport":transport,
            "build_tools_fingerprints_sha256":BUILD_TOOLS_FILES,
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
