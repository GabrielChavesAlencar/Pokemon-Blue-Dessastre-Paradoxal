"""Stage the original Wedgehurst station interior, not rail service or travel."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

from galar_postwick_pilot import HERE, check, dry_cells, loads, map_bytes, reachable, safe_file, table_values
from galar_wedgehurst import validate_ids as validate_opening

MID = 7023
KEY = "galar:swsh:wedgehurst_station"
SCHEMA = "blue-mapid-galar-wedgehurst-station-v1"
KANTO_INTERIOR = 278   # Lab Kanto player's house, original source Map007
ATLAS = "Interior general"
PNG_SIZE = 134214
PNG_SHA = "4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
SIZE = (27,18)
MARKS = {"vestibule":[13,16], "ticket_desk":[4,9], "shop_counter":[22,9],
         "boarding_barriers":[14,4], "waiting_area":[13,13]}
CAPS = {"street_exit":[13,17],"boarding_gate":[14,3]}
FLOOR = {".":760,"r":1177,"1":1245,"2":1246,"3":1247}
SOLID = set("WNXTMB")


def validate_ids(registry,candidate):
    validate_opening(registry,candidate)
    relevant = [r for r in candidate["maps"] if r["id"] == MID or r["key"] == KEY]
    check(relevant == [{"key":KEY,"name":"Wedgehurst Station","source_code":"named_area",
                        "id":MID,"state":"reference_only"}],
          "Wedgehurst station no longer has the expected candidate identity")


def geometry(doc):
    check((doc["schema"],doc["id"],doc["key"]) == (SCHEMA,MID,KEY)
          and doc["marks"] == MARKS and doc["caps"] == CAPS,
          "unexpected Wedgehurst station or approach")
    w,h = doc["size"]
    rows = doc["rows"]
    check((w,h) == SIZE and len(rows) == h and
          all(len(row) == w and set(row) <= SOLID|FLOOR.keys() for row in rows),
          "malformed Wedgehurst station")
    check(all(r[0] == r[-1] == "W" for r in rows) and
          rows[0] == "W"+"N"*(w-2)+"W" and rows[-1] == "W"*w,
          "public boundary is not sealed")
    check(rows[3][11:20] == "X"*9 and all(s in "WX" for s in rows[3])
          and all(rows[y] == "W"*w for y in (1,2)),
          "gates or unpaid northern boundary no longer sealed")
    check(rows[8][2:7] == "T"*5 and rows[8][20:25] == "M"*5
          and sum(r.count("T")+r.count("M") for r in rows) == 10,
          "ticket desk and separate shop counter required")
    check(rows[16][12:15] == "123" and rows[12].count("B") == 8,
          "missing vestibule or waiting benches")
    layer = w*h
    cells = [0]*(layer*3)
    open_cells, blocked = set(),set()
    for y,row in enumerate(rows):
        for x,s in enumerate(row):
            i = y*w+x
            if s in FLOOR:
                cells[i] = FLOOR[s]
                open_cells.add((x,y))
            else:
                blocked.add((x,y))
                if s in "WN":
                    cells[i] = 542 if s == "W" else 416
                else:
                    cells[i] = 760
                    # Reuse actual native Kanto counter/furnishing pairs
                    # without minting a new sheet or an interactable NPC.
                    cells[i+layer] = (1569 if s in "MB" else 1538) + x%2

    spawn = tuple(MARKS["vestibule"])
    check({tuple(v) for v in MARKS.values()} <= open_cells and
          reachable(spawn,open_cells) == open_cells and
          {tuple(v) for v in CAPS.values()} <= blocked,
          "a public area is disconnected or a future exit is open")
    return w,h,cells,open_cells,blocked


def stage(game,output,doc):
    game = game.resolve(strict=True)
    output = output.resolve()
    check(not output.exists() and output.parent.is_dir() and
          not output.is_relative_to(game) and not game.is_relative_to(output),
          "choose a new scratch directory outside the installed game")
    validate_ids(*(json.loads((HERE/f).read_bytes()) for f in ("extended_registry.json","galar_lab_candidate.json")))
    index = loads(safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    check(KANTO_INTERIOR in index and MID not in index and not any(
        re.fullmatch(r"map0*7023\.rxdata",p.name,re.IGNORECASE) for p in (game/"Data").iterdir()),
        "missing Kanto interior or conflicting station map")
    donor = loads(safe_file(game,"Data/Map278.rxdata",4_000_000))
    cat = loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    pid = donor.attrs["@tileset_id"]
    check(type(pid) is int and 0 < pid < len(cat) and cat[pid] is not None and
          cat[pid].name == "RPG::Tileset", "not the expected Kanto interior tileset slot")
    pal = cat[pid].attrs
    name = pal["@tileset_name"].decode("ascii")
    check(name in {ATLAS,"FRLG_Preview_"+ATLAS,"FRLG_Pilot_"+ATLAS,"BlueLab_kanto_"+ATLAS}
          and pal["@id"] == pid, "not the approved Kanto Interior general sheet")
    png = safe_file(game,f"Graphics/Tilesets/{name}.png",PNG_SIZE)
    check(len(png) == PNG_SIZE and sha256(png).hexdigest() == PNG_SHA and
          png.startswith(b"\x89PNG\r\n\x1a\n") and png[12:16] == b"IHDR",
          "installed Kanto Interior general does not match the authenticated sheet")
    pw,ph = struct.unpack_from(">II",png,16)
    _,pool = table_values(donor.attrs["@data"])
    _,flags = table_values(pal["@passages"])
    _,priority = table_values(pal["@priorities"])
    w,h,cells,open_cells,blocked = geometry(doc)
    used = set(cells)-{0}
    check(pw == 256 and ph%32 == 0 and used <= set(pool) and
          all(384 <= t < min(384+ph//4,len(flags),len(priority)) for t in used),
          "station includes a tile not observed in the Kanto interior donor")
    check(dry_cells(w,h,cells,flags) == open_cells,
          "source collision masks fail the sealed station contract")
    raw = map_bytes(w,h,cells,pid)
    receipt = {"map_id":MID,"key":KEY,"size":[w,h],"public_floor_cells":len(open_cells),
               "blocking_cells":len(blocked),"map_sha256":sha256(raw).hexdigest(),"events":0,
               "rail_service":False,"native":False,"integrated":False}
    output.mkdir()
    with (output/"Map7023.rxdata").open("xb") as f:
        f.write(raw)
    with (output/"station-receipt.json").open("x",encoding="utf8") as f:
        f.write(json.dumps(receipt,indent=2)+"\n")
    return receipt


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: galar_wedgehurst_station.py <Kanto MapID Lab game> <new scratch output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2]),
                          json.loads((HERE/"galar_wedgehurst_station_layout.json").read_bytes())),indent=2))
