"""Parked build/update-only audit of exact historical 991-map installer revisions."""
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import re
import subprocess

from physical_991_mismatch_diagnostic import emit_untrusted, summarize_manifest

REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
REF = "refs/heads/qa/mapid-regional-travel-kalos"
OLD = "8a09bdd9cd257794236366a690b5a14623422e3d"
NEW = "373fccf77f6ee08d6aec00f288531dec65a9e0f5"
PINS = {
    OLD: "166115ba52ec3f922a7e6b6dc2f231f80ddabf81b3a022509dcb3ba49e2a4c7f",
    NEW: "64580e0677cb6728d72f8b787e7f18d948224ac2c25a3bd5428e4eacdf726ce1",
}
MESA = "da0f71d9181b672c1918f3c342f11118c687f6059a46b16502845160733cc388"
OUTPUT = {OLD: "Blue-MapID-Lab-Previous.exe", NEW: "Blue-MapID-Lab.exe"}
CACHE = re.compile(r"MAPID_SETUP_PINNED_ARCHIVE_CACHE johto=[01] frlg=[01]\Z")
PHYS = re.compile(r"MAPID_SETUP_PHYSICAL_PORTABLE_READY maps=991 connections=110 receipt_sha256=[a-f0-9]{64}\Z")
NATIVE = "MAPID_SETUP_RUNTIME_COMPILED_NO_QA maps=991 johto_edges=42 hoenn_records=4 unova_tables=1 kalos_doors=20 installed=0"
MAX_MANIFEST = 32 * 1024 * 1024


def need(ok, why):
    if not ok:
        raise ValueError(why)


def evidence(lines, revision):
    warm = int(revision == NEW)
    action = "updated" if warm else "installed"
    cache = [line for line in lines if CACHE.fullmatch(line)]
    need(cache == [f"MAPID_SETUP_PINNED_ARCHIVE_CACHE johto={warm} frlg={warm}"],
         "historical cold/warm archive receipt differs")
    need(lines.count(f"MAPID_SETUP_EXE_INSTALL_OK revision={revision} scratch_removed=1") == 1 and
         lines.count(NATIVE) == 1 and sum(1 for line in lines if PHYS.fullmatch(line)) == 1,
         "physical portable setup receipts missing or ambiguous")
    transaction = re.compile(r"MAPID_SETUP_RUNTIME_TRANSACTION_OK (installed|updated) revision=([0-9a-f]{40}) runtime_sha256=([0-9a-f]{64})\Z")
    found = [m.groups() for line in lines if (m := transaction.fullmatch(line))]
    need(len(found) == 1 and found[0][:2] == (action,revision),
         "historical transaction receipt differs")
    return found[0][2]


def verify_version(d, deployment, revision, raw_pin, lines):
    version = d.all_parents(deployment / "versions" / revision)
    manifest = d.plain(version / "manifest.json")
    need(manifest.is_file() and 0 < manifest.stat().st_size <= MAX_MANIFEST,
         "unexpected runtime manifest size")
    raw = manifest.read_bytes()
    seen = sha256(raw).hexdigest()
    need(seen == raw_pin, "transaction and actual manifest disagree")
    if seen != PINS[revision]:
        print(f"KALOS_R12_991_UPDATE_REPLAY_PIN_MISMATCH revision={revision} observed={seen} no_export=1",flush=True)
        emit_untrusted(raw, revision, lines)
        raise ValueError("External manifest pin differs; no map or save inspected")
    d.verify(version, revision, PINS[revision])
    return {"revision": revision, "manifest_sha256": PINS[revision]}, raw


def perform(d, deployment, setup, no_save):
    previous = None
    for revision in (OLD, NEW):
        lines = setup(revision)
        observed = evidence(lines, revision)
        current, current_raw = verify_version(d, deployment, revision, observed, lines)
        need(d.read_state(deployment) == {"schema":d.OWNER,"current":current,"previous":previous},
             "unexpected installer deployment pointer")
        if previous is not None:
            # Reverify the complete baseline when the exact update has passed.
            d.verify(deployment / "versions" / OLD, OLD, PINS[OLD])
        no_save()
        previous = current
    # Only the final verified bytes, and only after both receipts, pointers,
    # full inventories and save fences have passed. Reuse the refusal
    # classifier verbatim so the results can be compared domain by domain.
    domains = summarize_manifest(current_raw, NEW)
    for domain, count, size, digest in domains:
        print(f"KALOS_991_DIAG_TRUSTED_DOMAIN domain={domain} files={count} bytes={size} sha256={digest} trusted=1",flush=True)
    print("KALOS_R12_991_UPDATE_REPLAY_EXACT_OK maps=991 links=110 prior_verified=1 warm_archives=2 no_save=1 no_gameplay=1 no_export=1",flush=True)


def main():
    need(os.name == "nt" and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
         os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("GITHUB_REPOSITORY") == REPO and
         os.getenv("GITHUB_REF") == REF, "requires the actual hosted allowlisted caller")
    tmp, work, local, roaming = (Path(os.environ[key]).resolve(strict=True) for key in
                                ("RUNNER_TEMP", "GITHUB_WORKSPACE","LOCALAPPDATA","APPDATA"))
    script = work / "current-recipe/scripts/mapid_windows/deployment.py"
    spec = spec_from_file_location("kalos_exact_373_deployment",script)
    need(spec is not None and spec.loader is not None,"exact verifier unavailable")
    d = module_from_spec(spec)
    spec.loader.exec_module(d)
    mesa = d.all_parents(tmp / "blue-mapid-verified-mesa.7z")
    need(os.getenv("BLUE_MAPID_SETUP_HOSTED_MESA") and
         Path(os.environ["BLUE_MAPID_SETUP_HOSTED_MESA"]).resolve(strict=True) == mesa and
         mesa.is_file() and mesa.stat().st_size < 600_000_000 and d.digest(mesa) == MESA,
         "exact CI renderer required")
    deployment = d.all_parents(local / "BlueMapIDLabDeployment")
    cache = d.all_parents(local / "BlueMapIDLabSetupCache")
    need(not os.path.lexists(deployment) and not os.path.lexists(cache),
         "expected first install in an empty disposable runner")

    def no_save():
        for p in {local,roaming}:
            need(not os.path.lexists(d.all_parents(p / "Blue MapID Lab")),
                 "unexpected game profile; no file opened or removed")

    def setup(revision):
        exe = d.all_parents(tmp / OUTPUT[revision])
        need(exe.is_file(), "expected exact compiler output")
        proc = subprocess.run([str(exe), "--install"], cwd=tmp,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=1900, check=False)
        if proc.returncode:
            print(f"KALOS_R12_991_UPDATE_REPLAY_SETUP_REFUSED revision={revision} exit={proc.returncode} no_export=1",flush=True)
            raise ValueError("Installer refused; opaque source log omitted")
        return proc.stdout.decode("utf-8","replace").splitlines()

    no_save()
    perform(d, deployment, setup, no_save)


if __name__ == "__main__":
    main()
