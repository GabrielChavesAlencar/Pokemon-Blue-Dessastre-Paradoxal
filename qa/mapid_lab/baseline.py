"""Read-only W00 baseline for Blue-MapID-Lab, intentionally not an installer."""
import base64
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
DONOR = "HazyCrazy/Pokemon-Decades"
DONOR_SHA = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
BASELINE = "ea3aaf9687a4cb08a98235b574dd4e0e39374b1a"
REGIONS = ("kanto", "johto", "hoenn", "sinnoh", "unova", "kalos", "alola", "galar", "paldea", "base")
MAP = re.compile(r"Data/Map(\d{3,5})\.rxdata", re.ASCII)
LIMITS = {
    "scripts/regions/audit.py": r"max\(|999|1000",
    "scripts/regions/install_kanto.py": r"999|1000|MapInfos",
    "scripts/battle_polish/RegionStart.rb": r"999|1000",
    "scripts/android/source_update.py": r"\\d\{3\}|def local_delta",
    "scripts/android/update_client.py": r"1000|999",
}
DOCS = ("docs/MAPIDS_REGISTRO_CENTRAL.md", "docs/BLUE_EXTENDED_MAPID_SYSTEM.md",
        "docs/BLUE_EXTENDED_MAPID_IMPLEMENTACAO_CODEX.md")


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args]).decode("utf-8").strip()


def api(path):
    req = Request("https://api.github.com/repos/" + DONOR + "/" + path,
                  headers={"Accept": "application/vnd.github+json", "User-Agent": "Blue-MapID-Lab"})
    if token := os.getenv("GH_TOKEN"):
        req.add_header("Authorization", "Bearer " + token)
    with urlopen(req, timeout=30) as response:
        return json.load(response)


def canonical_id(name):
    match = MAP.fullmatch(name)
    if not match:
        raise ValueError(f"noncanonical map path: {name}")
    result = int(match.group(1))
    if not 1 <= result <= 10_000 or name != f"Data/Map{result:03d}.rxdata":
        raise ValueError(f"invalid map path: {name}")
    return result


def collect(tree, index):
    by_id = {}
    mapinfo = None
    for row in tree:
        name = row["path"]
        if name == "Data/MapInfos.rxdata":
            mapinfo = row["sha"]
        if re.fullmatch(r"Data/Map[0-9].*\.rxdata", name):
            id_ = canonical_id(name)
            if id_ in by_id or row["type"] != "blob":
                raise ValueError(f"duplicate or invalid map entry: {name}")
            by_id[id_] = row["sha"]
    ids = [pair[0] for pair in index]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate in MapInfos inventory")
    if set(ids) != set(by_id):
        raise ValueError(f"index/file mismatch: indexed only {sorted(set(ids)-set(by_id))}; file only {sorted(set(by_id)-set(ids))}")
    return mapinfo, by_id


def run(destination):
    sha = git("rev-parse", "HEAD")
    if sha != os.getenv("GITHUB_SHA", sha):
        raise ValueError("checkout drift")
    base_commit = api("git/commits/" + DONOR_SHA)
    if base_commit["sha"] != DONOR_SHA:
        raise ValueError("donor commit drift")
    def read_tree(sha):
        reply = api("git/trees/" + sha)
        if reply.get("truncated") or reply["sha"] != sha:
            raise ValueError("truncated or wrong donor tree")
        return reply["tree"]

    root_tree_sha = base_commit["tree"]["sha"]
    data = [r["sha"] for r in read_tree(root_tree_sha) if r["path"] == "Data" and r["type"] == "tree"]
    if len(data) != 1:
        raise ValueError("cannot identify donor Data tree")
    tree = [dict(row, path="Data/" + row["path"]) for row in read_tree(data[0])]
    target = [row for row in tree if row["path"] == "Data/MapInfos.rxdata" and row["type"] == "blob"]
    if len(target) != 1:
        raise ValueError("cannot identify exact MapInfos")
    info = api("git/blobs/" + target[0]["sha"])
    raw = base64.b64decode("".join(info["content"].split()), validate=True)
    identity = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if identity != target[0]["sha"]:
        raise ValueError("MapInfos blob digest mismatch")
    with tempfile.TemporaryDirectory(prefix="blue-mapid-lab-w00-") as temp:
        source, parsed = Path(temp) / "MapInfos.rxdata", Path(temp) / "parsed.txt"
        source.write_bytes(raw)
        subprocess.run(["ruby", str(ROOT / "qa/mapid_lab/inventory.rb"), str(source), str(parsed)], check=True)
        index = [[int(n) for n in row.split(",")] for row in parsed.read_text().splitlines()]
    mapinfo, maps = collect(tree, index)
    if not maps:
        raise ValueError("donor has no maps")
    source_limits = {}
    for name, regex in LIMITS.items():
        lines = (ROOT / name).read_text(encoding="utf-8-sig").splitlines()
        matches = [{"line": i, "text": line.strip()} for i, line in enumerate(lines, 1) if re.search(regex, line)]
        if not matches:
            raise ValueError(f"audit anchor drift: {name}")
        source_limits[name] = matches
    docs = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in DOCS}
    registry = (ROOT / DOCS[0]).read_text(encoding="utf-8")
    conflicts = ("Kanto × Johto", "Kanto × piloto Unova", "Sinnoh × proposta de Unova")
    if any(c not in registry for c in conflicts):
        raise ValueError("known conflict evidence not found")
    report = {
        "marker": "MAPID_W00_BASELINE_OK", "checkout": sha, "planning_baseline": BASELINE,
        "installer_experiment": "Blue-MapID-Lab.exe",
        "status": "donor-and-source-audited-not-native-test",
        "donor": {"repo": DONOR, "commit": DONOR_SHA, "tree": root_tree_sha, "data_tree": data[0],
                  "mapinfos": mapinfo, "count": len(maps), "highest_id": max(maps),
                  "maps": [{"id": id_, "parent": parent, "blob": maps[id_]} for id_, parent in index]},
        "proposed_blocks": {name: [max(1, i * 1000), i * 1000 + 999] for i, name in enumerate(REGIONS)},
        "reserved_not_allocatable": [0, 10000], "static_limits": source_limits,
        "source_documents": docs, "legacy_documented_conflicts": list(conflicts),
        "not_proven": ["regional installed overlays physically audited", "every dynamic reference resolved",
                       "native Windows or JoiPlay", "any legacy migration or release"],
    }
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Pinned donor: {len(maps)} indexed maps, highest ID {max(maps)}")
    print(report["marker"])


if __name__ == "__main__":
    import sys
    run(Path(sys.argv[1]))
