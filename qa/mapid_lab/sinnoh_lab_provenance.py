"""SR02: verify the official Sinnoh archive and classify 144 reserved symbols."""
import json
import os
from pathlib import Path
import sys

from hoenn_lab_projection import gitblob
from sinnoh_lab_projection import ROOT, QA, unique
from verify_fixture import require

sys.path.insert(0,str(ROOT/"scripts/regions"))
from audit_sinnoh_expansion_f03 import audit_maps
from sinnoh_source_download import retry_download
from sinnoh_private_visual import PACKS, DONOR, LAKEFRONT, LAKEFRONT_SOURCE, INTERIOR_SIZES, verified_archive
from sinnoh_f11a_gym import GYM_SPECS
from sinnoh_f12c2_eterna_preview import SYMBOLS as ETERNA, layout

CONTRACTS = {
    "f04-city-sources":"cities",
    "f05-route-sources":"routes",
    "f06-natural-sources":"areas",
    "f07-interior-sources":"interiors",
    "f08c-exterior-sources":"source_maps",
    "f12b-windworks-source":"source_maps",
}
MARKER = "MAPID_SINNOH_SR02_128_SOURCE_16_AUTHORED_PROVENANCE_OK"


def run(work, out, *, setup_scratch=None):
    if setup_scratch is None:
        runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
        require(os.environ.get("GITHUB_ACTIONS") == "true","hosted Windows guard")
    else:
        from scripts.mapid_windows.deployment import all_parents, plain
        runner = all_parents(Path(setup_scratch)).resolve(strict=True)
        local = ROOT.parent
        owner = plain(local.parent/".blue-mapid-setup-owner")
        require(ROOT == local/"project" and runner == local/"scratch" and
                local.name.startswith("recipe-") and local.parent.name=="BlueMapIDLabSetupCache"
                and owner.is_file() and owner.read_text(encoding="ascii")=="blue-mapid-lab-setup-cache-v1",
                "Sinnoh preparation requires the owned portable setup checkout")
    require(sys.platform == "win32" and work.parent.resolve() == out.parent.resolve() == runner
            and work.name == "mapid-sinnoh-sr02" and not os.path.lexists(work)
            and not os.path.lexists(out), "not fresh disposable Windows work")
    work.mkdir()
    archive = work/PACKS["maps"][0]
    with archive.open("xb") as output:
        retry_download("maps",output)
    return classify_verified_archive(archive, out)


def classify_verified_archive(archive, out):
    """Parse the exact pin separately from the guarded Windows downloader."""
    require(archive.stat().st_size == 89_235_961,"unexpected original archive size")
    with verified_archive(archive,"maps") as src:
        all_maps, palettes = audit_maps(src)
    source = {r["source_id"]:r for r in all_maps}
    require(len(source)==len(all_maps)==238,"unexpected upstream map inventory")
    approved={r["symbol"]:r["mapid"] for r in json.loads((QA/"sinnoh_lab_candidate.json").read_bytes(),
                                                  object_pairs_hook=unique)["maps"]}
    receipt={}
    for topic, field in CONTRACTS.items():
        path = ROOT/f"data/regions/sinnoh-{topic}.json"
        for item in json.loads(path.read_bytes(),object_pairs_hook=unique)[field]:
            key = item["symbol"]
            raw = source[item["source_id"]]
            size = (item["width"],item["height"])
            require(key not in receipt and key in approved and not raw["issues"] and
                    item["sha256"]==raw["sha256"] and size==(raw["width"],raw["height"]) and
                    raw["name"]==item.get("source_name",item["label"]) and
                    ("parent_id" not in item or item["parent_id"]==raw["parent_id"]) and
                    ("source_tileset_id" not in item or item["source_tileset_id"]==raw["source_tileset_id"]),
                    "source contract changed for "+key)
            receipt[key]={"class":"original","id":approved[key],"source_file_id":raw["source_id"],
                          "sha256":raw["sha256"],"dim":list(size),"tileset":raw["source_tileset_id"],
                          "parent":raw["parent_id"],"contract":path.relative_to(ROOT).as_posix()}
    require(len(receipt)==122,"audited area contracts changed")
    for key, (source_id, title, size) in (DONOR | {LAKEFRONT:LAKEFRONT_SOURCE}).items():
        v = source[source_id]
        require(key not in receipt and key in approved and not v["issues"] and
                title.decode("ascii")==v["name"] and size==(v["width"],v["height"]),
                "verified original starter area differs: "+key)
        receipt[key]={"class":"original","id":approved[key],"source_file_id":source_id,
                      "sha256":v["sha256"],"dim":list(size),"tileset":v["source_tileset_id"],
                      "parent":v["parent_id"],"contract":"scripts/regions/sinnoh_private_visual.py"}
    require(len(receipt)==128 and len({r["source_file_id"] for r in receipt.values()})==128,
            "original source duplicated or missing")
    authored = {
        "scripts/regions/sinnoh_private_visual.py":set(INTERIOR_SIZES),
        "scripts/regions/sinnoh_f11a_gym.py":{spec[0] for spec in GYM_SPECS.values()},
        "scripts/regions/sinnoh_f12c2_eterna_preview.py":set(ETERNA),
    }
    require(sorted(map(len,authored.values())) == [4,4,8] and len(set().union(*authored.values()))==16 and
            all(layout(n) for n in range(1,5)),"authored source contracts changed")
    for path,keys in authored.items():
        hook = (ROOT/path).read_bytes()
        for key in keys:
            require(key in approved and key not in receipt,"duplicate or unknown authored symbol")
            receipt[key]={"class":"project_authored","id":approved[key],"builder":path,
                          "builder_blob_lf":gitblob(hook.replace(b"\r\n",b"\n")),"generated_by_this_run":False}
    require(receipt.keys()==approved.keys(),"unclassified reviewed destination")
    result={"marker":MARKER,"exact_original_archive_sha256":PACKS["maps"][1],
            "author_archive_pages":len(source),"source_original_verified":128,"authored_builder_refs":16,
            "ids_reserved":len(approved),"terrain_staged":0,"events_imported":False,"native_boot":False,
            "by_symbol":receipt}
    with out.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write("\n")
    print(MARKER,"archive_total=238 original=128 authored=16 staged=0")


if __name__ == "__main__":
    run(*(Path(p) for p in sys.argv[1:]))
