"""Read-only admission for the two-map Alola hosted Windows experiment.

Returns detached bytes, never edits Data, creates no index entries and launches no game.
The hosted runner must independently attest the source builder and sandbox.
"""
from hashlib import sha256
import re

from alola_meadow_seaward_overlay import CAVE, MEADOW, build_overlay, expect, sealed_maps, verify_overlay
import alola_melemele_meadow as meadow
import alola_seaward_approach as cave
from alola_trainers_school import audit_palette
from galar_mine01 import ATLAS_NAMES, ATLAS_SHA, KANTO_CAVE, TABLE_SHA
from galar_postwick_pilot import safe_file, table_values
from build_johto_events import EVENT_CLASSES
from stage import serialize
from server.ruby_marshal import loads

ANCHORS = {MEADOW:276, CAVE:KANTO_CAVE}
RESERVED = {MEADOW, CAVE, 6038}


def rebound(blobs, slots):
    expect(set(blobs) == set(slots) == set(ANCHORS) and
           all(type(s) is int and 1 <= s <= 9999 for s in slots.values()),
           "expected exactly two positive native palette slots")
    out = {}
    for mid, blob in blobs.items():
        obj = loads(blob)
        expect(obj.name == "RPG::Map", "unexpected generated object")
        obj.attrs["@tileset_id"] = slots[mid]
        out[mid] = serialize(obj, EVENT_CLASSES)
    return out


def admit(game):
    """Check current in-memory source and exact, unoccupied Kanto-built inputs."""
    game = game.resolve(strict=True)
    index = loads(safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    expect(isinstance(index,dict) and all(a in index for a in ANCHORS.values())
           and RESERVED.isdisjoint(index),"missing Kanto anchor or occupied Alola candidate ID")
    expect(not any(re.fullmatch(r"map0*603[678]\.rxdata",p.name,re.I) for p in (game/"Data").iterdir()),
           "candidate Alola map name already exists")
    tilesets = loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    slots, palettes = {}, {}
    for mid, anchor in ANCHORS.items():
        record = loads(safe_file(game,f"Data/Map{anchor}.rxdata",4_000_000))
        slot = record.attrs["@tileset_id"]
        expect(record.name=="RPG::Map" and type(slot) is int and 0<slot<len(tilesets)
               and tilesets[slot] is not None and tilesets[slot].name=="RPG::Tileset"
               and tilesets[slot].attrs.get("@id")==slot,"invalid Kanto owner palette")
        slots[mid],palettes[mid] = slot,tilesets[slot].attrs
    expect(len(set(slots.values()))==2,"cave and meadow cannot share a palette")

    plan = meadow.load_plan()
    layers,walls,_ = meadow.geometry(plan)
    audit_palette(game,tilesets,slots[MEADOW],plan,layers,walls)
    for table in ("@passages","@priorities","@terrain_tags"):
        _,values = table_values(palettes[MEADOW][table])
        expect(all(values[t]==0 for t in (meadow.GRASS,meadow.FLOWER)),"meadow plant collision changed")

    root = palettes[CAVE]
    name = root["@tileset_name"].decode("ascii")
    expect(name in ATLAS_NAMES,"unexpected cave atlas name")
    png=safe_file(game,f"Graphics/Tilesets/{name}.png",95424)
    expect(len(png)==95424 and sha256(png).hexdigest()==ATLAS_SHA
           and all(sha256(root[k].data).hexdigest()==v for k,v in TABLE_SHA.items()),
           "native cave art or tables differ from the verified Kanto tiles")
    values = [table_values(root[k])[1] for k in TABLE_SHA]
    expect(all([t[tile] for t in values]==role for tile,role in cave.ROLES.items()),
           "seaward candidate tile roles drifted")

    sealed=sealed_maps()
    authored=build_overlay(sealed)
    base,target=rebound(sealed,slots),rebound(authored,slots)
    result=verify_overlay(base,target)
    result.update(native_slots=slots, hosted_launch=False)
    return target,result
