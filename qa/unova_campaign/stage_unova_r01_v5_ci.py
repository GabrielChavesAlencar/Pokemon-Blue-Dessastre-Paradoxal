"""Static build of the approved V5 on the historical UR03 QA pilot."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from shutil import copy2
import sys

from mount_unova_r01_v5 import compile_overlay, geo, need, transfers, ROOT
sys.path.append(str(ROOT / "qa/mapid_lab"))
from unova_lab_windows_fieldwork import stage
from server.ruby_marshal import loads

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

def run(stock, work, approved):
    work.mkdir(exist_ok=False)
    work = work.resolve()
    pilot = work / "pilot"
    files, config = stage(stock.resolve(strict=True), pilot)
    data = pilot / "Data"
    stock_data = stock / "Data"
    stock_index = loads((stock_data / "MapInfos.rxdata").read_bytes())
    for mid in stock_index:
        name = f"Map{mid:03}.rxdata"
        copy2(stock_data / name, data / name)
    copy2(stock_data / "CommonEvents.rxdata", data / "CommonEvents.rxdata")
    before = {str(p.relative_to(pilot)): digest(p) for p in pilot.rglob("*") if p.is_file()}
    output = work / "r01-v5"
    report = compile_overlay(pilot, output, approved)
    after = {str(p.relative_to(pilot)): digest(p) for p in pilot.rglob("*") if p.is_file()}
    need(before == after, "Pilot modified during V5 overlay")
    need(set(report["candidate_sha256"]) == {
        "Data/Map4002.rxdata", "Data/Map4004.rxdata", "Data/Map4005.rxdata",
        "Data/Tilesets.rxdata", "Graphics/Tilesets/UnovaRoute01ApprovedV5.png"
    }, "V5 touched files outside its scope")
    for mid in (4002, 4005):
        old = loads((data / f"Map{mid}.rxdata").read_bytes())
        new = loads((output / "Data" / f"Map{mid}.rxdata").read_bytes())
        old_ports = {i: p for i, p in transfers(old) if p[:2] == [0, 4004]}
        for i, p in transfers(new):
            if i in old_ports and p[:2] == [0, 4004]:
                p[2:4] = old_ports[i][2:4]
        need(old == new, "A neighboring event, guard or map was changed")
    need(loads((output / "Data/Tilesets.rxdata").read_bytes())[:-1]
         == loads((data / "Tilesets.rxdata").read_bytes()), "Existing tilesets changed")
    report["historical_base"] = "UR03 pilot (4000-4006); not an Android or distribution base"
    report["original_pilot_size"] = len(config["ids"])
    report["original_pilot_doors"] = len(config["doors"])
    report["compiled_size_tiles"] = geo()["draft_size"]
    report["verified_existing_tilesets_preserved"] = True
    report["verified_neighbor_events_and_guards_preserved"] = True
    report["maps_mounted_in_qa"] = 1
    report["native_playability_verified"] = False
    (work / "r01-v5-static-receipt.json").write_text(json.dumps(report, indent=2) + "\n")
    print("UNOVA_R01_V5_APPROVED_ART_STATIC_OVERLAY_OK", flush=True)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("stock", "work", "approved"):
        p.add_argument("--" + arg, required=True, type=Path)
    a = p.parse_args()
    run(a.stock, a.work, a.approved)
