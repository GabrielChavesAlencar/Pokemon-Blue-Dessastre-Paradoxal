"""Build a bounded Coastal outdoor-class encounter slice from pinned native inputs.

This is a staged, separate QA output, not an installer. It rolls the normal
Paldea step system on selected dry terrain. It leaves every non-pilot cell,
map, event, passage, global encounter version and save alone.
"""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct

from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import loads, serialize, table, ROOT
from paldea_open_world_encounters import assemble_map
from stage_approved_opening_art import child, require

MAP_ID = 8083
OWNER = "paldea:sv:coastal_biome"
GRAPHIC = "Graphics/Tilesets/PaldeaApprovedGeometry8083.png"
MAP = "Data/Map8083.rxdata"
TILES = "Data/Tilesets.rxdata"
# The actual staged floor is authoritative; none of these points is opened here.
PRAIRIE = {(19,42),(19,43),(20,43),(19,44),(20,44),(21,44),(22,44),(31,44),
           (32,44),(19,45),(20,45),(21,45),(22,45),(32,45),(19,46),(20,46),(21,48),
           (25,42),(26,42)}
CLASSROOM = {(23,43),(24,43),(22,40),(22,39)}
# A curriculum slice from the Coastal prairie pool. Relative original
# weights 300/50/400/150 reduced by their common divisor. Other ordinary
# and biodiversity-gated species are outside the scope of this first slice.
ROWS = ((6,"GRIMER_1",58,68),(1,"MUK_1",58,68),(8,"EXEGGCUTE",58,68),
        (3,"EXEGGUTOR_1",58,68))
SOURCE = "https://bulbapedia.bulbagarden.net/wiki/Coastal_Biome#Pok%C3%A9mon"

def unpack_table(blob):
    payload = blob.data
    dim, width, height, layers, count = struct.unpack_from("<5I", payload)
    require((dim,height,layers,width)==(1,1,1,count) and len(payload)==20+2*count,
            "Expected a one-dimensional terrain table")
    return list(struct.unpack_from(f"<{count}H",payload,20))

def stage(base, pins_file, terrain_tag, out):
    base = base.resolve(strict=True)
    pins = json.loads(pins_file.read_text(encoding="utf8"))
    require(set(pins)=={MAP,TILES,GRAPHIC},"Expected exact native input references")
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use a fresh output")
    require(type(terrain_tag) is int and 1<=terrain_tag<=255,"Invalid terrain tag")
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([name for name, row in owners.items() if row["id"]==MAP_ID]==[OWNER] and
            owners[OWNER]["owner"]=="paldea","Unexpected MapID ownership")
    raw={}
    for rel,wanted in pins.items():
        raw[rel]=child(base,rel).read_bytes()
        require(sha256(raw[rel]).hexdigest()==wanted,"Unexpected input SHA-256: "+rel)
    obj,(w,h),cells=read_cells(raw[MAP])
    slot=obj.attrs["@tileset_id"]
    original=loads(raw[TILES])
    tiles=deepcopy(original)
    tile=tiles[slot]
    require(tile.attrs["@id"]==slot and
            tile.attrs["@tileset_name"]==b"PaldeaApprovedGeometry8083",
            "Unexpected Coastal Tileset")
    require(all(not item or terrain_tag not in unpack_table(item.attrs["@terrain_tags"])
                for item in tiles),"Terrain tag is already used by another Tileset")
    names=("@passages","@priorities","@terrain_tags")
    p,q,t=(unpack_table(tile.attrs[n]) for n in names)
    require(len(p)==len(q)==len(t)==386,"Unexpected Coastal terrain palette")
    p.append(0)
    q.append(0)
    t.append(terrain_tag)
    for n,arr in zip(names,(p,q,t)):
        tile.attrs[n]=table(arr)
    event_points = {(e.attrs["@x"], e.attrs["@y"]) for e in obj.attrs["@events"].values()}
    require({(23,43),(22,39)}<=event_points,"Expected the actual Coastal teacher and return gate")
    safe = {(x,y) for x in range(w) for y in range(h)
            if any(abs(x-u)+abs(y-v)<2 for u,v in CLASSROOM|event_points)}
    points = PRAIRIE - safe
    require(len(points)>=12 and all(cells[y*w+x]==385 for x,y in points),
            "Reviewed Coastal habitat is not on the mounted dry floor")
    mask = ["".join("W" if (x,y) in points else "." for x in range(w)) for y in range(h)]
    baked, taken=assemble_map(raw[MAP],map_id=MAP_ID,expected_sha256=pins[MAP],mask=mask,
        reserved=safe,dry_floor=385,wilderness=386,passages=p,priorities=q,terrain_tags=t,
        land_tag=terrain_tag,tileset_png=raw[GRAPHIC])
    require(set(taken)==points,"The exact reviewed cells changed")
    require(all(tl==original[i] for i,tl in enumerate(tiles) if i!=slot),
            "A different tileset record was modified")
    tiles_bytes=serialize(tiles)
    require(loads(tiles_bytes)==tiles,"Tilesets did not round-trip")
    pools={version:{period:ROWS for period in ("morning","day","evening","night")}
           for version in ("scarlet","violet")}
    data={"format":1,"maps":[{"map_id":MAP_ID,"shape":[w,h],"map_sha256":sha256(baked).hexdigest(),
          "reserved":sorted(safe),"habitats":[{"method":"land","step_chance":17,"cells":taken,"pools":pools}]}]}
    runtime=Path(__file__).with_name("paldea_habitat_runtime.rb").read_bytes()
    files={MAP:baked,TILES:tiles_bytes,"Data/blue-paldea-habitat/Coastal8083.json":(
           json.dumps(data,indent=2)+"\n").encode(),
           "Data/blue-paldea-habitat/Runtime.rb":runtime,
           "Data/blue-paldea-habitat/Boot.rb":Path(__file__).with_name("paldea_coastal_habitat_boot.rb").read_bytes()}
    receipt={"status":"qa_stage_only","base":pins,"terrain_tag":terrain_tag,"map_id":MAP_ID,
             "prairie_cells":len(taken),"reserved_cells":len(safe),"source":SOURCE,
             "species_scope":"selected outdoor-class subset; no biodiversity unlock or water",
             "files":{rel:sha256(blob).hexdigest() for rel,blob in files.items()}}
    files["coastal-habitats-receipt.json"]=(json.dumps(receipt,indent=2)+"\n").encode()
    for rel,blob in files.items():
        target=out/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(blob)
    print("PALDEA_COASTAL_HABITAT_PHASE1_STAGED",len(taken))

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("base",type=Path)
    cli.add_argument("pins",type=Path)
    cli.add_argument("terrain_tag",type=int)
    cli.add_argument("out",type=Path)
    a=cli.parse_args()
    stage(a.base,a.pins,a.terrain_tag,a.out)
