"""Mount Cascarrafa's battle court behind the existing auction, changing only Map8006."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_cabo_poco_path import ROOT
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData, serialize
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_kofu_approaches import CITY, CITY_ART, HALL_ART
from stage_approved_opening_art import child, require

MAP = f"Data/Map{CITY}.rxdata"
SECTOR = {(x, y) for x in range(37, 42) for y in range(38, 42)}
HOST, EXIT, LANDING = (40, 38), (37, 41), (37, 40)
HALL_ENTRY, HALL_EXIT, HALL_HOST, HALL_STAND = (86, 20), (86, 21), (87, 9), (87, 10)
DESK = (33, 42)
HALL_GROUND = {(171, 177, 169), (172, 173, 162), (164, 166, 151), (207, 213, 198)}
SCRIPT = "PaldeaCascarrafaKofu"


def samples(image, point):
    # Match the independently surveyed 8x8 interior pixel grid.
    x, y = point
    return [image.getpixel((32*x+i,32*y+j)) for i in range(2,31,4) for j in range(2,31,4)]


def transfer(method, xy, direction, fallback=None):
    page = event_page(warp=(CITY, *xy))
    steps = [(111, 0, [12, f"{SCRIPT}.{method}?(@event_id,get_character(0))".encode()]),
             (201, 1, [0, CITY, *xy, direction, 0])]
    if fallback is not None:
        steps += [(411, 0, []), (355, 1, [fallback])]
    page.attrs["@list"] = [command(*row) for row in [*steps, (412, 0, []), (0, 0, [])]]
    return page


def stage(base, archive, out):
    base, archive = (p.resolve(strict=True) for p in (base, archive))
    require(not out.exists() and not out.resolve().is_relative_to(base), "Use a fresh QA build")
    receipt = json.loads(child(base, "kofu-road-links-receipt.json").read_bytes())
    market = json.loads(child(base, "kofu-market-receipt.json").read_bytes())
    require(len(receipt["transfers"]) == 4 and not receipt["gym_entrance_open"] and
            not receipt["campaign_installed"], "Expected the exact guarded auction itinerary")
    original = child(base, MAP).read_bytes()
    map_obj, (w, h), cells = read_cells(original)
    old, _, predecessor = read_cells(original)
    require((w, h) == (105, 74) and not map_obj.attrs["@encounter_list"], "City grid drifted")
    actors = map_obj.attrs["@events"]
    clerk = market["actors"]["desk"]["event"]
    prior = actors[clerk]
    page, = prior.attrs["@pages"]
    fallback = b"PaldeaKofuMarket.run(@event_id,get_character(0),:desk)"
    require(prior.attrs["@name"] == b"Paldea: Kofu's forgotten wallet [QA]" and
            [prior.attrs["@x"], prior.attrs["@y"]] == [34, 42] and page.attrs["@trigger"] == 0 and
            any(fallback in entry.attrs["@parameters"] for entry in page.attrs["@list"]),
            "Expected the owned exterior wallet receptionist")
    idx = json.loads(child(archive, "index.json").read_bytes())["maps"]
    city = crop(archive, idx, CITY_ART)[0].convert("RGB")
    hall = crop(archive, idx, HALL_ART)[0].convert("RGB")
    # These pixels are the marked court, not the nearby blue water.
    require(all(sum(v in {(105, 166, 183), (223, 215, 167), (225, 232, 230)}
                    for v in samples(city, p)) >= 38 for p in SECTOR),
            "Approach would cross unverified court art")
    require(all(sum(v in HALL_GROUND for v in samples(hall, (x - 70, y - 2))) >= 26
                for x, y in [(86, 19), HALL_ENTRY]) and
            sum(v == (164, 166, 151) for v in samples(hall, (16, 19))) >= 30,
            "Reception floor or its painted exit changed")
    floor = {(i % w, i // w) for i, v in enumerate(cells[:w*h]) if v == 385}
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in actors.values()}
    court = SECTOR - {HOST, EXIT}
    added = (court | {(86, 19), HALL_ENTRY}) - floor
    require(not taken & (SECTOR | {HALL_EXIT, HALL_ENTRY, HALL_HOST}) and
            not floor & (SECTOR | {HALL_EXIT, HALL_HOST}) and DESK in connected(floor - taken, (1, 39)) and
            HALL_STAND in connected(floor | added, HALL_ENTRY) and
            connected(floor | added, LANDING) == court and
            HALL_ENTRY not in connected((floor | added) - taken, DESK),
            "Court or reception would open an unintended path")
    for x, y in added:
        i = y * w + x
        require(cells[i] == 384 and cells[i+w*h] == cells[i+2*w*h] == 0, "Existing layer would change")
        cells[i] = 385

    # Preserve every old wallet command and actor, adding just a conditional
    # clerk escort. No undocumented exterior door or collision is fabricated.
    page.attrs["@list"] = transfer("lobby", HALL_ENTRY, 8, fallback).attrs["@list"]
    def put(xy, title, page):
        return actor(actors, xy, ("Paldea: " + title + " [QA]").encode(), [page])
    ids = {
        "exterior_desk": clerk,
        "lobby_return": put(HALL_EXIT, "Exit Cascarrafa reception", transfer("leave_lobby", DESK, 4)),
        "court_escort": put(HALL_HOST, "Reception escort to Kofu's court", transfer("court", LANDING, 6)),
        "court_return": put(EXIT, "Exit Kofu's court", transfer("leave_court", HALL_STAND, 2)),
        "leader": put(HOST, "Kofu at the Cascarrafa battle court", event_page(
            script=f"{SCRIPT}.match(@event_id,get_character(0))", sprite="PaldeaQAKofuHost")),
    }
    map_obj.attrs["@data"] = RubyData("Table", struct.pack("<5I", 3, w, h, 3, len(cells)) +
                                     struct.pack(f"<{len(cells)}H", *cells))
    raw = serialize(map_obj, EVENT_CLASSES)
    current, shape, after = read_cells(raw)
    require(current == map_obj and shape == (w, h) and
            all(actors[k] == v for k, v in old.attrs["@events"].items() if k != clerk) and
            {i for i, (x, y) in enumerate(zip(predecessor, after)) if x != y} == {x+y*w for x,y in added},
            "Unauthorized event or terrain change")
    shutil.copytree(base, out)
    (out / MAP).write_bytes(raw)
    front = out / "Graphics/Trainers/PALDEA_QA_KOFU.png"
    require(not front.exists(), "Existing Kofu portrait cannot be replaced")
    with Image.open(child(base, "Graphics/Characters/PaldeaQAKofuHost.png")) as im:
        require(im.size == (112, 144), "Kofu QA sprite bounds changed")
        im.crop((0, 0, 28, 36)).resize((112, 144), Image.Resampling.NEAREST).save(front)
    rb = child(out, "paldea-opening-starter.rb")
    code = (ROOT / "qa/paldea_campaign/paldea_cascarrafa_kofu.rb").read_text(encoding="utf-8")
    rb.write_text(rb.read_text(encoding="utf-8") + "\n" + code, encoding="utf-8")
    subprocess.run(["ruby", "-c", str(rb)], check=True)
    require(all(p.read_bytes() == (out / "Data" / p.name).read_bytes() for p in (base / "Data").iterdir()
                if f"Data/{p.name}" != MAP), "Unexpected shared table or map change")
    (out / "kofu-gym-receipt.json").write_text(json.dumps({
        "mapid": CITY, "guard": "won Porto Marinada auction",
        "entry_method": "existing outside clerk escorts to approved reception",
        "events": ids, "court_cells": len(court), "added_cells": len(added),
        "badge": "regional ledger only", "reward": "MT022 / Chilling Water",
        "engine_tested": False, "campaign_installed": False,
    }, indent=2) + "\n", encoding="utf-8")
    print("PALDEA_APPROVED_KOFU_GYM_STATIC_OK", CITY, len(ids), len(court))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "archive", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    stage(args.base, args.archive, args.out)
