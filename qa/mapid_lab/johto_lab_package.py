"""Build and verify the two-map, Windows-only Johto Lab package. No legacy write path."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys

from compose_audit import JOHTO, JOHTO_ARCHIVE_SHA256, sha, summarize
from geometry_compose import compose
from johto_remap_inventory import MARKER as JR01
from projection import parse_map_file
from verify_fixture import require

ROOT = Path(__file__).resolve().parents[2]
VERSION = "blue-mapid-jr02-windows-terrain-v1"
IDS = {1000,1001}
CONTROL = {"Data/MapInfos.rxdata","Data/Tilesets.rxdata"}
SEAM = [1001,"North",0,1000,"South",0]
START = [1001,31,0]
ASSET = re.compile(r"Graphics/(?:Autotiles|Tilesets)/BlueLab_johto_[A-Za-z0-9 .()_-]+\.png\Z")


def verify(staged, m):
    require(m["marker"] == VERSION and m["author_sha256"] == JOHTO_ARCHIVE_SHA256 and
            m["source_map_ids"] == {"83":1000,"113":1001} and m["seam"] == SEAM and m["qa_start"] == START,
            "unapproved Johto profile, provenance or connection")
    hashes = m["staged"]["sha256"]
    present = {p.relative_to(staged).as_posix() for p in staged.rglob("*") if p.is_file() or p.is_symlink()}
    require(present == set(hashes) and CONTROL <= present and
            len(present) == len({p.casefold() for p in present}), "package file inventory or case drift")
    mapped = set()
    for rel, digest in hashes.items():
        p = staged / rel
        require(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(staged.resolve()),
                "package escapes staging")
        if rel not in CONTROL and not ASSET.fullmatch(rel):
            require(rel.startswith("Data/Map") and p.parent == staged / "Data", "unexpected package path")
            mapped.add(parse_map_file(p.name))
        require(re.fullmatch(r"[a-f0-9]{64}",digest) and sha(p.read_bytes()) == digest,
                "package digest mismatch")
    require(mapped == IDS, "exact Johto 1000–1001 set required")
    return hashes


def build(source, stock, jr01, staged, receipt):
    prior = json.loads(jr01.read_text(encoding="utf-8"))
    require(prior["marker"] == JR01 and prior["author_sha256"] == JOHTO_ARCHIVE_SHA256 and
            prior["legacy_aliases"] == [] and prior["applied"] is False, "missing isolated inventory")
    rows=[]
    for (src, _label, key), dst in zip(JOHTO,(1000,1001),strict=True):
        row, = [r for r in prior["maps"] if r["source_id"] == src]
        raw = (source / "Data" / f"Map{src:03d}.rxdata").read_bytes()
        require(row["target_id"] == dst and row["key"] == "johto:"+key and
                summarize(raw) == {k:v for k,v in row.items() if k not in ("key","source_id","target_id")},
                "source map changed after JR01")
        rows.append({"region":"johto","source_id":src,"lab_id":dst})
    result = compose({"johto":source},{"samples":rows},(stock/"Data/MapInfos.rxdata").read_bytes(),
                     (stock/"Data/Tilesets.rxdata").read_bytes(),staged)
    hashes = {name:sha(data) for name,data in result.pop("contents").items()}
    manifest = {"marker":VERSION,"author_sha256":JOHTO_ARCHIVE_SHA256,"source_map_ids":{"83":1000,"113":1001},
                "seam":SEAM,"qa_start":START,"staged":{"sha256":hashes,**result}}
    verify(staged,manifest)
    negative = (("marker","legacy-johto-600"),("source_map_ids",{"83":604,"113":1001}),
                ("qa_start",[604,31,0]),("seam",[1001,"North",0,2000,"South",0]))
    for field, value in negative:
        wrong = deepcopy(manifest)
        wrong[field] = value
        try:
            verify(staged,wrong)
        except ValueError:
            continue
        raise ValueError("accepted wrong profile field "+field)
    wrong = deepcopy(manifest)
    wrong["staged"]["sha256"]["Data/Map1000.rxdata"] = "0"*64
    try:
        verify(staged,wrong)
    except ValueError:
        pass
    else:
        raise ValueError("accepted incorrect Map1000 digest")
    require(not receipt.exists(),"refuse to overwrite receipt")
    receipt.write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    print("MAPID_JOHTO_JR02_ISOLATED_PACKAGE_OK")


if __name__ == "__main__":
    build(*(Path(p) for p in sys.argv[1:]))
