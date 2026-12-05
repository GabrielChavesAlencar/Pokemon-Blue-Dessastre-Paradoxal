"""Read-only comparison of two witnessed manifests. Never authorize, build or mount."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import stat

REVISION = "b6315916340adb316231dd5329596bcc50d4bfe5"
ORIGINAL_PIN = "399d194e9e66d12b1662dee6b5a911bdb338eedfa6945f06fdda86b9bf76e376"
FAILED_REBUILD_PIN = "0395171c15e37ce0605aed25c86c9b70486039a16d673bbdb6d7412cc7fe59be"
SCHEMA = "blue-mapid-lab-deployment-v1"
HEX = re.compile(r"[0-9a-f]{64}\Z")
MAP_FILE = re.compile(r"Data/Map[0-9]+\.rxdata\Z")
NAMED = frozenset({
    "Game.exe", "Game.ini", "mkxp.json", "errorlog.txt",
    "Data/Scripts.rxdata", "Data/PluginScripts.rxdata", "Data/MapInfos.rxdata",
    "Data/Tilesets.rxdata", "Data/messages.dat", "Data/messages_core.dat",
    "Data/map_connections.dat", "Data/map_metadata.dat", "Data/encounters.dat",
    "Data/blue-radical-ai.log",
})
MAX_MANIFEST = 24 * 1024 * 1024


def need(ok, why):
    if not ok:
        raise ValueError(why)


def no_duplicates(pairs):
    result = dict(pairs)
    need(len(pairs) == len(result), "Duplicate JSON key")
    return result


def manifest_bytes(path):
    # This tool takes existing manifest files only, never a directory to scan.
    # No link to a different deployment, device or unbounded special file.
    p = Path(path).absolute()
    need(p.name == "manifest.json", "Expected a manifest.json file")
    for q in (p, *p.parents):
        attrs = q.lstat()
        need(not stat.S_ISLNK(attrs.st_mode) and
             not getattr(attrs, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0),
             "Redirected manifest path")
    before = p.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_size <= MAX_MANIFEST, "Invalid manifest file")
    with p.open("rb") as stream:
        raw = stream.read(MAX_MANIFEST + 1)
    after = p.lstat()
    fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns", "st_mode", "st_file_attributes")
    need(all(getattr(before, field, None) == getattr(after, field, None) for field in fields) and
         len(raw) == before.st_size, "Manifest changed while reading")
    return raw


def load_rows(raw, expected_pin):
    need(type(expected_pin) is str and HEX.fullmatch(expected_pin) and
         sha256(raw).hexdigest() == expected_pin, "Manifest differs from independent witness")
    obj = json.loads(raw, object_pairs_hook=no_duplicates)
    need(type(obj) is dict and set(obj) == {"schema", "revision", "files"} and
         obj["schema"] == SCHEMA and obj["revision"] == REVISION and type(obj["files"]) is dict,
         "Unexpected manifest schema or recipe revision")
    canonical = (json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode("utf8")
    need(canonical == raw, "Manifest is not the original canonical serialization")
    rows = obj["files"]
    folded = set()
    for path, row in rows.items():
        parts = path.split("/")
        need(all(part and part not in (".", "..") and not part.endswith((".", " ")) and
                 not any(ord(c)<32 or c in '\\<>:"|?*' for c in part) for part in parts) and
             not PurePosixPath(path).is_absolute() and path.casefold() not in folded,
             "Invalid runtime row path")
        folded.add(path.casefold())
        need(type(row) is dict and set(row) == {"size", "sha256"} and
             type(row["size"]) is int and row["size"] >= 0 and
             type(row["sha256"]) is str and HEX.fullmatch(row["sha256"]), "Invalid runtime row")
    need({"Game.exe", "Data/MapInfos.rxdata", "Data/Tilesets.rxdata"} <= rows.keys() and
         sum(bool(MAP_FILE.fullmatch(path)) for path in rows) == 990,
         "Not the witnessed 990-map deployment shape")
    return rows


def group(path):
    if MAP_FILE.fullmatch(path):
        return "map_bytes"
    if path.startswith("Data/") and path.lower().endswith((".rxdata", ".dat")):
        return "other_data"
    top = path.split("/", 1)[0]
    return {"Plugins": "plugin_sources", "PBS": "pbs_sources", "Graphics": "graphics",
            "Audio": "audio", "Data": "other_data"}.get(top, "other_runtime")


def compare(left, right):
    counts = {kind: Counter() for kind in ("removed", "added", "changed")}
    named = {}
    changed_map_ids = []
    for path in sorted(left.keys() | right.keys()):
        if path not in left:
            kind = "added"
        elif path not in right:
            kind = "removed"
        elif left[path] != right[path]:
            kind = "changed"
        else:
            continue
        counts[kind][group(path)] += 1
        if path in NAMED:
            named[path] = {"kind": kind, "before": left.get(path), "after": right.get(path)}
        if MAP_FILE.fullmatch(path):
            changed_map_ids.append(int(Path(path).stem[3:]))
    return {"diagnostic_only": True, "runtime_verified": False, "overlay_performed": False,
            "rows": {kind: dict(v) for kind, v in counts.items()},
            "allowlisted_controls": named, "changed_map_ids": sorted(changed_map_ids)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("old_manifest")
    p.add_argument("failed_rebuild_manifest")
    a = p.parse_args()
    left = load_rows(manifest_bytes(a.old_manifest), ORIGINAL_PIN)
    right = load_rows(manifest_bytes(a.failed_rebuild_manifest), FAILED_REBUILD_PIN)
    print(json.dumps(compare(left, right), sort_keys=True))


if __name__ == "__main__":
    main()
