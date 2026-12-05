"""Diagnose a refused 991 rebuild; output is never a substitute authentication pin."""
from hashlib import sha256
import json
import re

MAX = 32*1024*1024
HEX = re.compile(r"[0-9a-f]{64}\Z")
VALID_PATH = re.compile(r"[^/\\\x00-\x1f]+(?:/[^/\\\x00-\x1f]+)*\Z")
RECEIPT = re.compile(r"MAPID_SETUP_PHYSICAL_PORTABLE_READY maps=991 connections=110 receipt_sha256=([0-9a-f]{64})\Z")
AUDIO = re.compile(r"MAPID_HOENN_AUTHORED_BGM_STAGED maps=([0-9]{1,3})/211 source_cues=([0-9]{1,3}) tracks=([0-9]{1,2})/37 littleroot=([01]) route101=([01]) generated_maps=0\Z")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def wire(doc):
    return (json.dumps(doc, sort_keys=True, separators=(",", ":"))+"\n").encode()


def domain(path):
    low = path.casefold()
    if re.fullmatch(r"data/map[0-9]+\.rxdata",low):
        return "maps"
    for k in ("mapinfos.rxdata","tilesets.rxdata","map_metadata.dat","map_connections.dat","encounters.dat","scripts.rxdata","pluginscripts.rxdata"):
        if low=="data/"+k:
            return k.replace(".","_")
    if low.startswith("plugins/"):
        return "plugin_sources"
    if low.startswith("audio/bgm/blue_hoenn_"):
        return "hoenn_bgm"
    if low.startswith("audio/"):
        return "other_audio"
    if low.startswith("graphics/"):
        return "graphics"
    if low.startswith("pbs/"):
        return "pbs"
    if low.startswith("data/"):
        return "other_data"
    return "other_runtime"


def summarize_manifest(raw, revision):
    need(0 < len(raw) <= MAX, "manifest size")
    doc = json.loads(raw)
    need(type(doc) is dict and set(doc) == {"schema","revision","files"} and
         doc["schema"] == "blue-mapid-lab-deployment-v1" and doc["revision"] == revision and
         type(doc["files"]) is dict and len(doc["files"]) <= 90000 and wire(doc) == raw, "manifest schema")
    folded = set()
    groups = {}
    for path, row in doc["files"].items():
        need(VALID_PATH.fullmatch(path) and all(part not in (".","..") and ":" not in part
             for part in path.split("/")) and path.casefold() not in folded, "manifest paths")
        folded.add(path.casefold())
        need(type(row) is dict and set(row) == {"sha256","size"} and type(row["size"]) is int and
             0 <= row["size"] < (1<<40) and isinstance(row["sha256"],str) and HEX.fullmatch(row["sha256"]),
             "manifest row")
        groups.setdefault(domain(path),{})[path]=row
    return [(tag,len(rows),sum(row["size"] for row in rows.values()),sha256(wire(rows)).hexdigest())
            for tag,rows in sorted(groups.items())]


def stdout_witness(lines):
    candidates = [m for line in lines if (m:=AUDIO.fullmatch(line))]
    receipts = [m for line in lines if (m:=RECEIPT.fullmatch(line))]
    a = tuple(map(int,candidates[0].groups())) if len(candidates)==1 else ()
    if a and not (0 <= a[0] <= a[1] <= 211 and 0 <= a[2] <= 37):
        a=()
    return a, receipts[0].group(1) if len(receipts)==1 else ""


def emit_untrusted(raw, revision, stdout):
    a, receipt = stdout_witness(stdout)
    if a:
        print(f"KALOS_991_DIAG_BGM maps={a[0]} cues={a[1]} tracks={a[2]} littleroot={a[3]} route101={a[4]} trusted=0")
    else:
        print("KALOS_991_DIAG_BGM witness_absent_or_ambiguous=1 trusted=0")
    if receipt:
        print(f"KALOS_991_DIAG_HOENN_PROLOGUE sha256={receipt} trusted=0")
    try:
        pairs = summarize_manifest(raw, revision)
    except (ValueError, UnicodeError, OverflowError, TypeError, RecursionError):
        print("KALOS_991_DIAG_DECLARED_INVENTORY refused=1 trusted=0",flush=True)
        return
    for domain_name, count, size, digest in pairs:
        print(f"KALOS_991_DIAG_DECLARED_DOMAIN domain={domain_name} files={count} bytes={size} sha256={digest} trusted=0")
