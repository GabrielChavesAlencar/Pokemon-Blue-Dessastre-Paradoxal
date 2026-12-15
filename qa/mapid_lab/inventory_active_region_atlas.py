"""Read-only atlas evidence. Never emits an owners/spots activation manifest."""
import argparse
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import struct
import subprocess

REGIONS = {
    "DECADES": ["Beatha", "Decades"], "KANTO": ["Kanto"], "JOHTO": ["Johto"], "HOENN": ["Hoenn"],
    "SINNOH": ["Sinnoh"], "UNOVA": ["Unova"], "KALOS": ["Kalos"], "ALOLA": ["Alola"],
    "GALAR": ["Galar"], "PALDEA": ["Paldea", "Kitakami", "Blueberry Academy", "Terarium"], "HISUI": ["Hisui"],
}
def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args])

def read_pbs(raw):
    records, last = {}, None
    for line in raw.decode("utf-8-sig").splitlines():
        line = line.split("#", 1)[0].strip()
        header = re.fullmatch(r"\[(\d+)\]", line)
        if header:
            key = int(header[1])
            if key in records:
                raise ValueError(f"duplicate PBS index {key}")
            last = records[key] = {}
        elif last is not None and "=" in line:
            key, value = map(str.strip, line.split("=", 1))
            last.setdefault(key.lower(), []).append(value)
    return records

def owner_from_name(name):
    return next((key for key, names in REGIONS.items() if name in names), None)

def analyze(label, repo, ref):
    sha = git(repo, "rev-parse", ref).decode().strip()
    catalog = {}
    for row in git(repo, "ls-tree", "-rlz", sha).split(b"\0"):
        if not row:
            continue
        details, path = row.split(b"\t", 1)
        _, kind, blob, size = details.decode().split()
        if kind == "blob":
            name = path.decode()
            if re.search(r"(?:^|/)(?:PBS/(?:town_map|map_metadata)\.txt|Data/(?:Map0*\d+\.rxdata|MapInfos.rxdata|town_map.dat|map_metadata.dat)|Graphics/UI/Town Map/(?:Regions/)?[^/]+\.png)$", name, re.I):
                catalog[name] = (blob, int(size))
    cache = {}
    def row(path):
        blob, size = catalog[path]
        if blob not in cache:
            if size > 25 * 1024 * 1024:
                raise ValueError(f"unexpectedly large atlas source: {path}")
            data = git(repo, "cat-file", "blob", blob)
            if len(data) != size:
                raise ValueError(path)
            cache[blob] = data
        data = cache[blob]
        result = {"path": path, "git_blob": blob, "sha256": hashlib.sha256(data).hexdigest(),
                  "lfs_pointer": data.startswith(b"version https://git-lfs.github.com/spec/v1\n")}
        if path.lower().endswith(".png"):
            result["png_dimensions"] = list(struct.unpack(">II", data[16:24])) if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) > 24 else None
        return result, data

    files = [row(p)[0] for p in catalog if not re.search(r"/Map0*\d+\.rxdata$", p, re.I)]
    source_pbs, errors = [], []
    for name in catalog:
        if not name.lower().endswith("pbs/town_map.txt"):
            continue
        prefix = name[: -len("PBS/town_map.txt")]
        metadata_path = prefix + "PBS/map_metadata.txt"
        try:
            town = read_pbs(row(name)[1])
            metadata = read_pbs(row(metadata_path)[1]) if metadata_path in catalog else {}
        except (ValueError, UnicodeError) as exc:
            errors.append([name, str(exc)])
            continue
        names = {}
        for index, data in town.items():
            for filename in data.get("filename", []):
                names.setdefault(filename.lower(), []).append(index)
        records = []
        for index, data in town.items():
            record_name = data.get("name", [""])[0]
            filename = data.get("filename", [""])[0]
            candidate_art = [path for path in catalog if path.startswith(prefix + "Graphics/UI/Town Map/") and PurePosixPath(path).name.lower() == filename.lower()]
            points = set()
            for p in data.get("point", []):
                fields = next(csv.reader([p], skipinitialspace=True))
                if len(fields) >= 7 and all(re.fullmatch(r"\d+", v.strip()) for v in fields[4:7]) and int(fields[4]) > 0:
                    points.add(tuple(map(int, fields[4:7])))
            def physical(mid):
                return any(prefix + f"Data/Map{mid:0{width}d}.rxdata" in catalog for width in (3,4))
            anchored = sorted(mid for mid, m in metadata.items() if len(m.get("mapposition", [])) == 1 and re.fullmatch(fr"{index}\s*,\s*\d+\s*,\s*\d+", m["mapposition"][0]))
            records.append({"index": index, "name": record_name, "owner_name_candidate": owner_from_name(record_name),
                "record_filename": filename, "same_file_index_aliases": names.get(filename.lower(), []),
                "candidate_art_paths": candidate_art, "map_position_ids": anchored,
                "physical_position_ids": [mid for mid in anchored if physical(mid)],
                "native_fly_rows_unverified": sorted(points),
                "fly_points_with_physical_body_in_same_tree": [p for p in sorted(points) if physical(p[0])]})
        source_pbs.append({"pbs": name, "records": records})
    return {"lineage": label, "commit": sha, "indexed_physical_bodies_in_tree": sum(bool(re.search(r"/Map0*\d+\.rxdata$", p)) for p in catalog),
            "exact_file_receipts": files, "source_pbs": source_pbs, "parse_errors": errors}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--repo",nargs=3,action="append",required=True,metavar=("LABEL","PATH","REF"))
    p.add_argument("--out",required=True)
    args=p.parse_args()
    results=[analyze(*row) for row in args.repo]
    output={"format":1,"evidence_only":True,"booted":False,"verified_installed_foreign_atlases":[],
            "authorized_fly_points":[],
            "missing_authority_by_region":{r:"signed installed regional art, physical owner/position and native destination proof required" for r in REGIONS},
            "lineages":results}
    Path(args.out).write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n")
    for r in results:
        records=[rec for p in r["source_pbs"] for rec in p["records"]]
        owners=sorted({d["owner_name_candidate"] for d in records if d["owner_name_candidate"]})
        print(f"{r['lineage']} {r['commit']}: files={len(r['exact_file_receipts'])}; PBS={len(records)}; exact name candidates={owners}; aliases={sum(len(d['same_file_index_aliases'])>1 for d in records)}; explicit positions={sum(len(d['map_position_ids']) for d in records)}; native point rows unverified={sum(len(d['native_fly_rows_unverified']) for d in records)}; parse errors={r['parse_errors']}")
    print("MAPID_ATLAS_EVIDENCE_ONLY_OK verified_installed_foreign_atlases=0 armed_fly_points=0 no_boot")

if __name__ == "__main__":
    main()
