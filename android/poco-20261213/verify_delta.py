"""Validate the published POCO game delta without extracting or running it."""
from hashlib import sha256
from pathlib import Path, PurePosixPath
import json
import re
import tarfile

ROOT = Path(__file__).resolve().parent
ALLOW = re.compile(
    r"(?:Data/Map[0-9]{3,4}\.rxdata|Data/(?:MapInfos|Scripts|Tilesets)\.rxdata|"
    r"Data/map_connections\.dat|Data/[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)?\.(?:rb|json|csv|txt)|"
    r"Graphics/(?:Characters|Tilesets)/[a-zA-Z0-9_-]+\.png|PBS/map_connections\.txt|mkxp\.json)"
)
FORBID = re.compile(r"(?i)userdata|savebackup|backup.de.saves|(^|/)game\.rxdata|(^|/)(?:file|auto)[ _-]?[0-9a-h]\.rxdata")

def must(ok, message):
    if not ok:
        raise SystemExit(message)

def digest(b):
    return sha256(b).hexdigest()

def main():
    cfg = json.loads((ROOT / "manifest.json").read_text(encoding="utf8"))
    must(cfg["format"] == "mapid-android-delta-v1", "Unknown manifest")
    wanted = cfg["files"]
    stamp = cfg["artifact"]
    must(stamp["name"] == "mapid-poco-20261213.tar.gz" and len(wanted) == 98, "Bad package scope")
    path = ROOT / stamp["name"]
    must(path.is_file() and not path.is_symlink() and path.stat().st_size == stamp["bytes"]
         and path.stat().st_size <= 6_000_000, "Unexpected archive size")
    must(digest(path.read_bytes()) == stamp["sha256"], "Wrong archive SHA-256")
    found = set()
    total = 0
    with tarfile.open(path, "r:gz") as delta:
        for member in delta:
            name = member.name
            native = PurePosixPath(name)
            must(member.isfile() and name not in found and not native.is_absolute()
                 and ".." not in native.parts and not FORBID.search(name)
                 and ALLOW.fullmatch(name) and name in wanted, "Unexpected archive entry " + name)
            need = wanted[name]
            total += member.size
            must(member.size == need["bytes"] and 0 < member.size < 5_000_000
                 and total <= 16_000_000, "Unexpected file size for " + name)
            handle = delta.extractfile(member)
            body = handle.read(member.size + 1)
            must(len(body) == member.size and digest(body) == need["sha256"], "Hash mismatch for " + name)
            found.add(name)
    must(found == set(wanted), "Package did not cover the manifest")
    must({"Data/Map2000.rxdata", "Data/Map5130.rxdata", "Data/Map6010.rxdata",
          "Data/Map7000.rxdata", "Data/blue-kanto-music.txt"} <= found, "Missing region data")
    for local in sorted((ROOT / "sources").rglob("*")):
        if local.is_file():
            rel = local.relative_to(ROOT / "sources").as_posix()
            must(rel in wanted and not local.is_symlink()
                 and digest(local.read_bytes()) == wanted[rel]["sha256"], "Source differs: " + rel)
    print(f"MAPID_POCO_GITHUB_DELTA_OK files={len(found)} saves=0 no_install=true")

if __name__ == "__main__":
    main()
