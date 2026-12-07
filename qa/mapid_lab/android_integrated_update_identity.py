"""Build-identity and change planning for the separate Android MapID channel.

This module is read-only. Callers must separately verify package provenance,
hold an installation lock, and apply any changes transactionally.
"""
from hashlib import sha256
import json
import re
import unicodedata

CHANNEL = "android-mapid-integrated"
STABLE_DIR = "BlueMapID-Android-Integrado"
FORMAT = 1
HEX = re.compile(r"[0-9a-f]{64}\Z")
REV = re.compile(r"[0-9a-f]{40}\Z")
SAVES = re.compile(r"(?:^|/)(?:saves?|[^/]*[-_]saves?|game(?:[0-9_ -].*)?\.(?:rxdata|sav|dat)|[^/]+\.sav)(?:$|/)",re.I)
BLOCKED = frozenset({".git",".blue-work",".blue-backups"})
DEVICE = re.compile(r"(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?\Z",re.I)


def need(v, error):
    if not v:
        raise ValueError(error)


def canonical_path(path):
    need(type(path) is str and path and path == unicodedata.normalize("NFC",path)
         and not any(c in path for c in '\\:*?"<>|') and not any(ord(c)<32 for c in path)
         and not SAVES.search(path),"unsafe or protected inventory path")
    need(all(p not in {"",".",".."} and p.casefold() not in BLOCKED and
             not p.endswith((".", " ")) and not DEVICE.fullmatch(p) for p in path.split("/")),
         "unsafe or protected inventory path")
    return path


def validate(m):
    need(type(m) is dict and set(m)=={"format","channel","base","release","files"},
         "invalid source manifest schema")
    need(type(m["format"]) is int and m["format"]==FORMAT and m["channel"]==CHANNEL
         and isinstance(m["base"],str) and REV.fullmatch(m["base"])
         and type(m["release"]) is int and m["release"]>0, "unknown source manifest format")
    files=m["files"]
    need(type(files) is dict and files,"empty inventory")
    folded=set()
    for name, meta in files.items():
        key=canonical_path(name).casefold()
        need(key not in folded,"case-insensitive file collision")
        folded.add(key)
        need(type(meta) is dict and set(meta)=={"sha256","size"} and
             type(meta["size"]) is int and meta["size"]>=0 and
             isinstance(meta["sha256"],str) and HEX.fullmatch(meta["sha256"]),"invalid file digest")
    for key in folded:
        parts=key.split("/")
        need(not any("/".join(parts[:n]) in folded for n in range(1,len(parts))),
             "file used as a directory")
    return files


def identity(manifest):
    validate(manifest)
    return sha256(json.dumps(manifest,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()


def plan(previous, target, observed):
    """Accept only an exact predecessor and construct a read-only update plan.

    'observed' contains only digest records for previous owned files, not user saves.
    No fallback to the Lab or old Android layout. Source package lookup happens later.
    """
    p, t = validate(previous), validate(target)
    old, new = identity(previous), identity(target)
    need(type(observed) is dict and observed==p,"installed owned files differ from receipt")
    need(target["release"]>previous["release"] or new==old,"downgrade or conflicting same-release payload")
    need(previous["base"]==target["base"],"different base needs its own reviewed migration")
    pfold={x.casefold():x for x in p}
    need(all(pfold.get(x.casefold(),x)==x for x in t),"case-only renames require a reviewed migration")
    retired=sorted(p.keys()-t.keys())
    changed=sorted(k for k in t if t[k]!=p.get(k))
    return dict(install_dir=STABLE_DIR,old=old,new=new,no_op=new==old,
                fetch=changed,remove=retired,fetch_bytes=sum(t[k]["size"] for k in changed))
